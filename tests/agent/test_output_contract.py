import pytest
from src.agent.models.output_contract import (
    AgentOutput,
    Citation,
    ResponseSection,
    ConceptMap,
    DiagramNode,
    DiagramEdge,
    LectureChunk,
    LectureChunkResult,
)


def _minimal_output() -> dict:
    return {
        "contract_version": "1.0",
        "keywords": ["contrastive learning"],
        "sections": [{"id": "s1", "heading": "Overview", "content": "..."}],
    }


def test_minimal_valid_output():
    out = AgentOutput.model_validate(_minimal_output())
    assert out.contract_version == "1.0"
    assert out.keywords == ["contrastive learning"]


def test_full_output_contract():
    data = {
        "contract_version": "1.0",
        "keywords": ["contrastive learning", "InfoNCE", "embedding space"],
        "summary": "Contrastive learning trains encoders via positive/negative pairs.",
        "visualizations": [
            {
                "kind": "concept_map",
                "title": "Contrastive Learning",
                "nodes": [{"id": "n1", "label": "Contrastive Learning"}],
                "edges": [{"from": "n1", "to": "n1", "label": "self"}],
            }
        ],
        "sections": [
            {"id": "s1", "heading": "What is contrastive learning?", "content": "..."}
        ],
        "citations": [
            {
                "id": "c1",
                "title": "Week 5 Lecture — Representation Learning",
                "kind": "lecture",
                "url": "https://youtu.be/0CsfUgSDd2A",
                "locator": "12:34",
            }
        ],
        "general_knowledge_flag": None,
        "follow_up_questions": ["What is SimCLR?", "How does MoCo differ?"],
        "go_deeper": ["https://arxiv.org/abs/2002.05709"],
    }
    out = AgentOutput.model_validate(data)
    assert len(out.citations) == 1
    assert out.citations[0].kind == "lecture"
    assert out.citations[0].locator == "12:34"
    assert isinstance(out.visualizations[0], ConceptMap)


def test_citation_kinds():
    for kind in ("lecture", "paper", "web"):
        c = Citation(id="x", title="t", kind=kind, url="https://example.com")
        assert c.kind == kind


def test_lecture_chunk_schema():
    chunk = LectureChunk(
        chunk_id="c1",
        course_name="AI Agents Bootcamp",
        youtube_link="https://youtu.be/abc",
        week_number=5,
        video_number=1,
        date="042526",
        day="Monday",
        video_type="Main Lecture",
        speaker="Asif Qamar",
        transcribed_text="...",
        start_time="12:34",
        end_time="17:02",
        section="Representation Learning",
        key_concepts=["contrastive learning"],
        topics=["representation learning"],
        prerequisite_concepts=["softmax"],
        depth_level="intermediate",
        associated_equations=["L = -log(...)"],
        related_topics=["metric learning"],
        research_papers=["chen2020simclr"],
        book_names=[],
        references_to_code=[],
    )
    result = LectureChunkResult(chunk=chunk, similarity_score=0.91)
    assert result.similarity_score == 0.91
    assert result.chunk.video_type == "Main Lecture"
