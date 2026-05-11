"""
Scenario trace tests for the orchestrator pipeline.
All external services are mocked — no Qdrant, no LLM, no MCP calls hit.
These verify the reasoning pipeline structure without external services.
"""
import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from src.agent.models.output_contract import AgentOutput


def _mock_agent_response() -> str:
    """Minimal valid 7-part output contract JSON the mocked agent returns."""
    return json.dumps({
        "contract_version": "1.0",
        "keywords": ["contrastive learning", "InfoNCE loss"],
        "summary": "Contrastive learning pulls similar pairs together in embedding space.",
        "visualizations": [
            {
                "kind": "concept_map",
                "title": "Contrastive Learning",
                "nodes": [{"id": "n1", "label": "Contrastive Learning"}],
                "edges": [],
            }
        ],
        "sections": [
            {
                "id": "s1",
                "heading": "What is contrastive learning?",
                "content": "Contrastive learning trains encoders via positive/negative pairs.",
            }
        ],
        "citations": [
            {
                "id": "c1",
                "title": "Week 5 — Representation Learning",
                "kind": "lecture",
                "url": "https://youtu.be/0CsfUgSDd2A",
                "locator": "12:34",
            }
        ],
        "general_knowledge_flag": None,
        "follow_up_questions": ["What is SimCLR?", "How does MoCo differ?"],
        "go_deeper": ["https://arxiv.org/abs/2002.05709"],
    })


@pytest.mark.asyncio
async def test_run_query_returns_chat_turn():
    """
    Scenario: student asks a single-hop lecture question.
    Verify run_query returns a well-formed ChatTurn with an AgentOutput.
    """
    mock_event = MagicMock()
    mock_event.is_final_response.return_value = True
    mock_event.content.parts = [MagicMock(text=_mock_agent_response())]

    async def mock_run_async(*args, **kwargs):
        yield mock_event

    with patch("src.agent.orchestrator.pipeline.build_agent"), \
         patch("src.agent.orchestrator.pipeline.InMemorySessionService") as mock_svc, \
         patch("src.agent.orchestrator.pipeline.Runner") as mock_runner_cls:

        mock_svc.return_value.create_session = AsyncMock()
        mock_runner = MagicMock()
        mock_runner.run_async = mock_run_async
        mock_runner_cls.return_value = mock_runner

        # Reset the cached runner so our mock takes effect
        import src.agent.orchestrator.pipeline as pipeline_mod
        pipeline_mod._runner = None

        from src.agent.orchestrator.pipeline import run_query
        turn = await run_query("What is contrastive learning?")

    assert turn.user_query == "What is contrastive learning?"
    assert turn.agent_output.contract_version == "1.0"
    assert len(turn.agent_output.keywords) >= 1
    assert len(turn.agent_output.sections) >= 1
    assert turn.agent_output.citations is not None


@pytest.mark.asyncio
async def test_run_query_fallback_on_bad_json():
    """
    Scenario: agent returns malformed JSON.
    Verify pipeline falls back to a minimal valid AgentOutput rather than crashing.
    """
    mock_event = MagicMock()
    mock_event.is_final_response.return_value = True
    mock_event.content.parts = [MagicMock(text="This is not JSON at all.")]

    async def mock_run_async(*args, **kwargs):
        yield mock_event

    with patch("src.agent.orchestrator.pipeline.build_agent"), \
         patch("src.agent.orchestrator.pipeline.InMemorySessionService") as mock_svc, \
         patch("src.agent.orchestrator.pipeline.Runner") as mock_runner_cls:

        mock_svc.return_value.create_session = AsyncMock()
        mock_runner = MagicMock()
        mock_runner.run_async = mock_run_async
        mock_runner_cls.return_value = mock_runner

        import src.agent.orchestrator.pipeline as pipeline_mod
        pipeline_mod._runner = None

        from src.agent.orchestrator.pipeline import run_query
        turn = await run_query("What is contrastive learning?")

    assert turn.agent_output.contract_version == "1.0"
    # Fallback now uses sections (not summary) — check the error heading is present
    assert len(turn.agent_output.sections) == 1
    assert "parse" in turn.agent_output.sections[0].heading.lower()
