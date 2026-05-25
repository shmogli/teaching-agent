#!/bin/bash
# Example search queries for the paper_database.
# Run any of these from the paper_pipeline directory.
# Usage: ./example_searches.sh
#   or copy individual commands and run them directly.

cd "$(dirname "$0")"

echo "========================================"
echo "1. General text search — RAG"
echo "========================================"
uv run python search_papers.py "What is retrieval augmented generation?" --top-k 5

echo ""
echo "========================================"
echo "2. Find figures — attention mechanism"
echo "========================================"
uv run python search_papers.py "attention mechanism diagram" --type figure --top-k 5

echo ""
echo "========================================"
echo "3. Find figures — neural network architecture"
echo "========================================"
uv run python search_papers.py "neural network architecture block diagram" --type figure --top-k 5

echo ""
echo "========================================"
echo "4. Paper-specific search — flood forecasting"
echo "========================================"
uv run python search_papers.py "flood prediction using machine learning" --folder 6_GoogleFloodForcasting --top-k 5

echo ""
echo "========================================"
echo "5. Paper-specific search — AI agents"
echo "========================================"
uv run python search_papers.py "agent reasoning and acting" --folder 4_Synergizing --top-k 5

echo ""
echo "========================================"
echo "6. Citation ranking — most cited papers"
echo "========================================"
uv run python search_papers.py "AI agents" --citations --top-k 6

echo ""
echo "========================================"
echo "7. Search across crawled web content"
echo "========================================"
uv run python search_papers.py "bias in facial recognition" --type crawled_chunk --top-k 5

echo ""
echo "========================================"
echo "8. AIMA textbook — search algorithms"
echo "========================================"
uv run python search_papers.py "search algorithms in artificial intelligence" --folder "5_Artificial Intelligence: A Modern Approach" --top-k 5

echo ""
echo "========================================"
echo "9. Skin cancer classification figures"
echo "========================================"
uv run python search_papers.py "skin cancer classification deep learning" --type figure --top-k 5

echo ""
echo "========================================"
echo "10. Generative agents memory architecture"
echo "========================================"
uv run python search_papers.py "generative agents memory and planning" --folder o4_GenerativeAgents --top-k 5
