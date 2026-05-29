import asyncio
import json
import logging
import re
import time
import uuid
from urllib.parse import urlparse, parse_qs
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

from src.agent.orchestrator.agent import build_agent
from src.agent.dspy.signatures import QueryDecomposer
from src.agent.dspy.tool_router import ToolRouter
from pydantic import TypeAdapter
from src.agent.models.output_contract import AgentOutput, ChatTurn, Citation, Visualization as VizType

_viz_adapter: TypeAdapter = TypeAdapter(VizType)
from src.agent.tools.lecture_retriever.qdrant_retriever import retrieve
from src.agent.tools.figure_generator.generator import make_figure

logger = logging.getLogger(__name__)


_runner: Runner | None = None
_session_service = InMemorySessionService()

APP_NAME = "teaching_agent"


def _get_runner() -> Runner:
    global _runner
    if _runner is None:
        _runner = Runner(
            agent=build_agent(),
            app_name=APP_NAME,
            session_service=_session_service,
        )
    return _runner


async def run_query(query: str, session_id: str | None = None) -> ChatTurn:
    """
    Main entry point: takes a user query, runs the full ReAct pipeline,
    and returns a structured ChatTurn with an AgentOutput.

    DSPy seam: QueryDecomposer pre-processes the query into sub-queries.
    The agent prompt already instructs decomposition, so in the stub phase
    this is a passthrough — swap the stub for a real DSPy predictor in Pillar 2.

    RLVR seam: a fine-tuned tool router (Pillar 4) would pre-classify which
    tools to call and inject that as a hint into the prompt context here.
    """
    try:
        return await _run_query_inner(query=query, session_id=session_id)
    except Exception:
        logger.exception("run_query failed for query=%r", query)
        raise


async def _run_query_inner(query: str, session_id: str | None = None) -> ChatTurn:
    runner = _get_runner()
    session_id = session_id or str(uuid.uuid4())

    try:
        await _session_service.create_session(
            app_name=APP_NAME,
            user_id="student",
            session_id=session_id,
        )
    except Exception:
        pass  # session already exists from a previous turn — reuse it

    # DSPy query decomposition: break into focused sub-queries for multi-query retrieval
    subqueries, tool_hints = QueryDecomposer.decompose(query)
    enriched_query = " ".join(subqueries)  # For prompt context, show all subqueries

    # RLVR: Tool router predicts best tools for this query
    try:
        predicted_tools = ToolRouter.select_tools(query)
        logger.info("Tool router predicted: %s", predicted_tools)
    except Exception as e:
        logger.warning("Tool routing failed, using decomposer hints: %s", e)
        predicted_tools = tool_hints

    # Pre-retrieve lecture chunks and inject as context.
    # Multi-query retrieval: retrieve top-3 per subquery, deduplicate by chunk_id.
    # These chunks are also used below to construct lecture citations directly,
    # bypassing the LLM so citations are always accurate and never duplicated.
    lecture_context = ""
    chunks = []
    try:
        seen_ids = set()
        for sq in subqueries:
            for r in retrieve(sq, top_k=3):
                if r.chunk.chunk_id not in seen_ids:
                    chunks.append(r)
                    seen_ids.add(r.chunk.chunk_id)
        if chunks:
            lines = []
            for r in chunks:
                c = r.chunk
                lines.append(
                    f"[{c.chunk_id}] Week {c.week_number} Video {c.video_number} | "
                    f"YouTube: {c.youtube_link} | Start: {c.start_time}\n"
                    f"Topic: {c.section}\n{c.transcribed_text[:400]}"
                )
            lecture_context = "RETRIEVED LECTURE CHUNKS:\n\n" + "\n\n---\n\n".join(lines) + "\n\n"
            logger.info("Pre-retrieved %d lecture chunks for context", len(chunks))
    except Exception as e:
        logger.warning("Pre-retrieval failed: %s", e)

    # Include tool hints in the prompt so the agent knows which tools are recommended
    tool_context = f"Recommended tools: {', '.join(predicted_tools)}\n\n"

    prompt = f"{tool_context}{lecture_context}Student question: {enriched_query} /no_think"
    user_message = genai_types.Content(
        role="user",
        parts=[genai_types.Part(text=prompt)],
    )

    # Some models (e.g. gpt-oss-120b) occasionally emit {"param": } with an
    # empty value for a required tool argument, which is valid JS but not JSON.
    # Patch json.loads for the duration of the ADK call to recover gracefully.
    _orig_loads = json.loads
    def _lenient_loads(s, *args, **kwargs):
        try:
            return _orig_loads(s, *args, **kwargs)
        except json.JSONDecodeError:
            if isinstance(s, str):
                logger.warning("ADK emitted malformed tool-arg JSON (patching): %r", s)
                fixed = s
                fixed = re.sub(r':\s*([,}])', r': null\1', fixed)      # {"k": } or {"k": ,}
                fixed = re.sub(r':\s*undefined\b', ': null', fixed)     # JS undefined
                fixed = re.sub(r':\s*NaN\b', ': null', fixed)           # JS NaN
                fixed = re.sub(r':\s*Infinity\b', ': null', fixed)      # JS Infinity
                if fixed.count('{') > fixed.count('}'):                 # truncated
                    fixed += '}'
                try:
                    return _orig_loads(fixed, *args, **kwargs)
                except json.JSONDecodeError:
                    logger.warning("Lenient JSON: still invalid after patch %r → %r; using {}", s, fixed)
                    return {}
            raise
    json.loads = _lenient_loads

    raw_response = ""
    try:
        async for event in runner.run_async(
            user_id="student",
            session_id=session_id,
            new_message=user_message,
        ):
            if event.is_final_response() and event.content and event.content.parts:
                # The model may return multiple parts: thinking text followed by JSON.
                # Find the last text part that looks like JSON; fall back to last text part.
                text_parts = [p.text for p in event.content.parts if getattr(p, 'text', None)]
                json_parts = [t for t in text_parts if t.strip().startswith('{')]
                raw_response = json_parts[-1] if json_parts else (text_parts[-1] if text_parts else "")
    finally:
        json.loads = _orig_loads

    agent_output = _parse_output(raw_response)

    # --- Citation reconstruction ---
    # Lecture citations are built directly from the Qdrant-retrieved chunks,
    # not from the LLM output.  This eliminates hallucinated URLs, duplicates,
    # and format inconsistencies in one step.
    # Non-lecture citations (papers, web) come from the LLM and are deduplicated
    # by canonical URL key.

    lecture_cits: list[Citation] = []
    seen_video: set[str] = set()
    for r in chunks:
        c = r.chunk
        if not c.youtube_link:
            logger.debug("Skipping chunk %s — no youtube_link", c.chunk_id)
            continue
        key = _citation_key(c.youtube_link)
        logger.debug(
            "CITATION chunk=%s video=%s week=%s start=%r end=%r url=%r key=%r %s",
            c.chunk_id, c.video_number, c.week_number,
            c.start_time, c.end_time, c.youtube_link, key,
            "DUPLICATE-SKIP" if key in seen_video else "KEEP",
        )
        if key in seen_video:
            continue
        seen_video.add(key)
        dur = _duration_label(c.start_time, c.end_time)
        lecture_cits.append(Citation(
            id=c.chunk_id,
            title=f"Week {c.week_number}, Video {c.video_number} · {c.start_time}{dur}",
            kind="lecture",
            url=c.youtube_link,
            locator=c.start_time or None,
        ))

    non_lecture_cits: list[Citation] = []
    seen_other: set[str] = set()
    for cit in (agent_output.citations or []):
        if cit.kind == "lecture":
            continue
        key = _citation_key(cit.url)
        if key in seen_other:
            continue
        seen_other.add(key)
        non_lecture_cits.append(cit)

    all_citations = lecture_cits + non_lecture_cits
    agent_output = agent_output.model_copy(
        update={"citations": all_citations or None}
    )

    # Always generate a concept map so every answer has a visualization.
    # Use the first keyword the LLM identified; fall back to the raw query.
    concept = (agent_output.keywords or [enriched_query])[0]
    viz_dict = await asyncio.to_thread(make_figure, concept)
    # Validate through Pydantic so camelCase aliases (e.g. react_code → reactCode)
    # are applied correctly when serialising to JSON for the frontend.
    viz_model = _viz_adapter.validate_python(viz_dict)
    agent_output = agent_output.model_copy(update={"visualizations": [viz_model]})

    return ChatTurn(
        id=str(uuid.uuid4()),
        created_at=_now_ms(),
        user_query=query,
        agent_output=agent_output,
    )


def _parse_output(raw: str) -> AgentOutput:
    """
    Parse the agent's JSON response into AgentOutput.
    Handles:
      - Clean JSON responses
      - Markdown code-fenced JSON (```json ... ```)
      - Qwen3 thinking mode output (reasoning text followed by JSON)
    Falls back to a minimal AgentOutput on total parse failure.
    """
    # Strip Qwen3 <think>...</think> blocks before any parsing attempt
    text = re.sub(r"<think>[\s\S]*?</think>", "", raw).strip()

    # Try 1: direct JSON parse
    try:
        data = json.loads(text)
        return AgentOutput.model_validate(data)
    except Exception:
        pass

    # Try 2: strip markdown code fences
    try:
        fenced = re.search(r"```(?:json)?\s*([\s\S]+?)```", text)
        if fenced:
            data = json.loads(fenced.group(1).strip())
            return AgentOutput.model_validate(data)
    except Exception:
        pass

    # Try 3: positional scan for first valid JSON object
    try:
        decoder = json.JSONDecoder()
        for idx, ch in enumerate(text):
            if ch == "{":
                try:
                    data, _ = decoder.raw_decode(text, idx)
                    return AgentOutput.model_validate(data)
                except (json.JSONDecodeError, Exception):
                    continue
    except Exception:
        pass

    logger.warning("_parse_output: all attempts failed, raw length=%d", len(raw))
    return AgentOutput(
        sections=[{"id": "err", "heading": "Could not parse response", "content": "The model returned an unexpected format. Please try again."}],
    )


def _citation_key(url: str) -> str:
    """Canonical deduplication key for a citation URL.

    YouTube links (all variants) → the bare video ID, e.g. "yt:q6WsatuJYpU".
    This collapses youtu.be/X, youtube.com/watch?v=X, /embed/X, /shorts/X
    with any timestamp into a single key so the same video is never listed twice.

    Non-YouTube links → scheme + netloc + path with query params stripped.
    """
    try:
        parsed = urlparse(url)
        netloc = parsed.netloc.lower()
        if netloc in ("youtu.be", "www.youtu.be"):
            return f"yt:{parsed.path.lstrip('/').split('/')[0]}"
        if "youtube.com" in netloc:
            qs = parse_qs(parsed.query)
            if "v" in qs:
                return f"yt:{qs['v'][0]}"
            parts = [p for p in parsed.path.strip("/").split("/") if p]
            if len(parts) >= 2 and parts[0] in ("embed", "shorts", "v"):
                return f"yt:{parts[1]}"
        return f"{parsed.scheme}://{netloc}{parsed.path.rstrip('/')}"
    except Exception:
        return url


def _duration_label(start: str, end: str) -> str:
    """Return ' (N min)' from time strings. Supports H:MM:SS, MM:SS, and bare seconds."""
    try:
        def to_s(t: str) -> int:
            p = t.strip().split(":")
            if len(p) == 3:
                return int(p[0]) * 3600 + int(p[1]) * 60 + int(p[2])
            if len(p) == 2:
                return int(p[0]) * 60 + int(p[1])
            return int(p[0])
        dur = to_s(end) - to_s(start)
        if dur <= 0:
            return ""
        mins = max(1, round(dur / 60))
        return f" ({mins} min)"
    except Exception:
        return ""


def _now_ms() -> int:
    return int(time.time() * 1000)
