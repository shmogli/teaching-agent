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
from src.agent.models.output_contract import AgentOutput, ChatTurn, Citation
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

    # DSPy query decomposition stub — passthrough until Pillar 2 is wired
    decomposed = QueryDecomposer.decompose(query)
    enriched_query = decomposed if decomposed != query else query

    # Pre-retrieve lecture chunks and inject as context.
    # These chunks are also used below to construct lecture citations directly,
    # bypassing the LLM so citations are always accurate and never duplicated.
    lecture_context = ""
    chunks = []
    try:
        chunks = retrieve(enriched_query, top_k=5)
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

    prompt = f"{lecture_context}Student question: {enriched_query} /no_think"
    user_message = genai_types.Content(
        role="user",
        parts=[genai_types.Part(text=prompt)],
    )

    raw_response = ""
    async for event in runner.run_async(
        user_id="student",
        session_id=session_id,
        new_message=user_message,
    ):
        author = getattr(event, 'author', '?')
        is_final = event.is_final_response()
        has_content = bool(event.content and event.content.parts)
        part_types = [type(p).__name__ for p in event.content.parts] if has_content else []
        logger.info("EVENT author=%s final=%s parts=%s", author, is_final, part_types)

        if has_content:
            for i, part in enumerate(event.content.parts):
                if hasattr(part, 'function_call') and part.function_call:
                    logger.info("  part[%d] FUNCTION_CALL: %s(%s)", i, part.function_call.name, list(part.function_call.args.keys()))
                elif hasattr(part, 'function_response') and part.function_response:
                    logger.info("  part[%d] FUNCTION_RESPONSE: %s", i, part.function_response.name)
                elif hasattr(part, 'text') and part.text:
                    logger.info("  part[%d] TEXT (first 200): %s", i, repr(part.text[:200]))

        if is_final and has_content:
            # The model may return multiple parts: thinking text followed by JSON.
            # Find the last text part that looks like JSON; fall back to last text part.
            text_parts = [p.text for p in event.content.parts if getattr(p, 'text', None)]
            json_parts = [t for t in text_parts if t.strip().startswith('{')]
            raw_response = json_parts[-1] if json_parts else (text_parts[-1] if text_parts else "")

    logger.info("=== RAW LLM RESPONSE (first 2000 chars) ===\n%s", raw_response[:2000])
    agent_output = _parse_output(raw_response)
    logger.info("=== PARSE RESULT: summary=%r, sections=%d ===", agent_output.summary, len(agent_output.sections))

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
    viz = await asyncio.to_thread(make_figure, concept)
    agent_output = agent_output.model_copy(update={"visualizations": [viz]})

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
    logger.info("=== TEXT AFTER THINK STRIP (first 500 chars) ===\n%s", text[:500])

    # Try 1: direct JSON parse
    try:
        data = json.loads(text)
        logger.info("=== PARSE: Try 1 (direct JSON) SUCCEEDED ===")
        return AgentOutput.model_validate(data)
    except Exception as e:
        logger.warning("=== PARSE: Try 1 (direct JSON) FAILED: %s ===", e)

    # Try 2: strip markdown code fences
    try:
        fenced = re.search(r"```(?:json)?\s*([\s\S]+?)```", text)
        if fenced:
            data = json.loads(fenced.group(1).strip())
            logger.info("=== PARSE: Try 2 (markdown fence) SUCCEEDED ===")
            return AgentOutput.model_validate(data)
    except Exception as e:
        logger.warning("=== PARSE: Try 2 (markdown fence) FAILED: %s ===", e)

    # Try 3: positional scan — find the first syntactically valid JSON object
    # anywhere in the text. Unlike a greedy regex this correctly handles nested
    # braces and stops at the exact closing } of the root object, so thinking
    # text that contains { } pairs won't corrupt the match.
    try:
        decoder = json.JSONDecoder()
        for idx, ch in enumerate(text):
            if ch == "{":
                try:
                    data, _ = decoder.raw_decode(text, idx)
                    logger.info("=== PARSE: Try 3 (positional scan) SUCCEEDED at offset %d ===", idx)
                    return AgentOutput.model_validate(data)
                except (json.JSONDecodeError, Exception):
                    continue
    except Exception as e:
        logger.warning("=== PARSE: Try 3 (positional scan) FAILED: %s ===", e)

    # Final fallback — log the raw text for debugging and return a clean error.
    logger.error("=== PARSE: ALL ATTEMPTS FAILED ===\nRaw text (first 1000):\n%s", text[:1000])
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
