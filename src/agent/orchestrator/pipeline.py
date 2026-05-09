import json
import uuid
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

from src.agent.orchestrator.agent import build_agent
from src.agent.dspy.signatures import QueryDecomposer
from src.agent.models.output_contract import AgentOutput, ChatTurn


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

    await _session_service.create_session(
        app_name=APP_NAME,
        user_id="student",
        session_id=session_id,
    )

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
        if event.is_final_response() and event.content and event.content.parts:
            raw_response = event.content.parts[0].text

    agent_output = _parse_output(raw_response)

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
    text = raw.strip()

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

    # Try 3: find a JSON object anywhere in the text (handles Qwen3 thinking prefix)
    try:
        match = re.search(r"\{[\s\S]+\}", text)
        if match:
            data = json.loads(match.group(0))
            return AgentOutput.model_validate(data)
    except Exception:
        pass

    # Final fallback
    return AgentOutput(
        summary=raw,
        sections=[],
    )


def _now_ms() -> int:
    import time
    return int(time.time() * 1000)
