#!/usr/bin/env python3
"""
Debug a single query without starting the full FastAPI server.

This script lets you step through:
  1. Query decomposition (DSPy)
  2. Lecture retrieval (Qdrant embedding + search)
  3. Agent reasoning (ReAct with MCP tools)
  4. Response formatting

Usage:
  uv run python debug_scripts/debug_query.py

Set breakpoints in:
  - src/agent/orchestrator/pipeline.py (run_query, _run_query_inner)
  - src/agent/orchestrator/agent.py (build_agent, agent.run)
  - src/agent/tools/lecture_retriever/qdrant_retriever.py (retrieve)

Key variables to watch:
  - decomposed: the DSPy-decomposed query
  - lecture_context: pre-retrieved Qdrant chunks
  - agent_result: the ReAct chain-of-thought output
  - final_output: the structured ChatTurn response
"""
import asyncio
import json
import sys
from pathlib import Path

# Ensure repo root is in path for imports
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

from src.agent.orchestrator.pipeline import run_query


async def main():
    """Run a sample query through the full pipeline for debugging."""
    # Modify this query to test different scenarios
    test_query = "What is RAG and how does it work?"

    print("=" * 80)
    print("🧠 Teaching Agent Debug Query")
    print("=" * 80)
    print(f"\nQuery: {test_query}\n")
    print("To debug this, set breakpoints in:")
    print("  • src/agent/orchestrator/pipeline.py")
    print("  • src/agent/orchestrator/agent.py")
    print("  • src/agent/tools/lecture_retriever/qdrant_retriever.py\n")
    print("-" * 80 + "\n")

    try:
        result = await run_query(query=test_query, session_id="debug-session")

        print("\n" + "=" * 80)
        print("✅ Response Received")
        print("=" * 80)

        # Pretty print the response
        result_dict = result.model_dump(by_alias=True)
        print(json.dumps(result_dict, indent=2))

    except Exception as e:
        print(f"\n❌ Error during query execution:")
        print(f"{type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
