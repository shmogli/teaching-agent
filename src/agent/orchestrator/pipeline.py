import json
import logging
import uuid
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

from src.agent.orchestrator.agent import build_agent
from src.agent.dspy.signatures import QueryDecomposer
from src.agent.models.output_contract import AgentOutput, ChatTurn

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

    # /no_think disables Qwen3's chain-of-thought thinking mode so it
    # outputs the JSON contract directly instead of reasoning text first.
    user_message = genai_types.Content(
        role="user",
        parts=[genai_types.Part(text=f"{enriched_query} /no_think")],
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
    import re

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

    # Try 3: find a JSON object anywhere in the text (handles residual thinking prefix)
    try:
        match = re.search(r"\{[\s\S]+\}", text)
        if match:
            data = json.loads(match.group(0))
            logger.info("=== PARSE: Try 3 (regex JSON) SUCCEEDED ===")
            return AgentOutput.model_validate(data)
    except Exception as e:
        logger.warning("=== PARSE: Try 3 (regex JSON) FAILED: %s ===", e)

    # Final fallback — show the raw (post-think-strip) response so developers
    # can see exactly what the LLM returned when JSON parsing failed.
    logger.error("=== PARSE: ALL ATTEMPTS FAILED — falling back to raw display ===")
    return AgentOutput(
        sections=[],
        summary=f"[DEV] JSON parsing failed. Raw model output:\n\n{text}",
    )


def _now_ms() -> int:
    import time
    return int(time.time() * 1000)
