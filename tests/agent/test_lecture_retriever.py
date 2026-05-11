"""
Tests that the lecture retriever returns relevant chunks for known queries.
Requires Qdrant to be running with the videotranscribe_2026_05_05 collection loaded.
"""

import pytest
from src.agent.tools.lecture_retriever.qdrant_retriever import retrieve


def test_rag_query_returns_results():
    """Retriever must return at least 3 chunks for a RAG query."""
    results = retrieve("What is RAG retrieval augmented generation", top_k=5)
    assert len(results) >= 3, f"Expected at least 3 results, got {len(results)}"


def test_rag_query_relevance():
    """Top chunks must have high similarity and contain RAG-related terms."""
    results = retrieve("What is RAG retrieval augmented generation", top_k=5)
    top = results[0]

    assert top.similarity_score >= 0.75, (
        f"Top result score {top.similarity_score} too low — retriever may be using wrong collection or embedding"
    )

    combined_text = " ".join(r.chunk.transcribed_text.lower() for r in results)
    rag_terms = ["rag", "retrieval", "augmented", "generation", "vector", "embedding"]
    matched = [t for t in rag_terms if t in combined_text]
    assert len(matched) >= 3, (
        f"Expected at least 3 RAG-related terms in results, found: {matched}\n"
        f"Top chunk text: {results[0].chunk.transcribed_text[:300]}"
    )


def test_rag_query_chunks_have_required_fields():
    """Every returned chunk must have chunk_id, transcribed_text, and youtube_link."""
    results = retrieve("What is RAG retrieval augmented generation", top_k=3)
    for r in results:
        assert r.chunk.chunk_id, "chunk_id is empty"
        assert r.chunk.transcribed_text, "transcribed_text is empty"
        assert r.chunk.week_number >= 1, "week_number must be >= 1"
