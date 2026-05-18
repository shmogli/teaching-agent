#!/bin/bash
# Stop all teaching-agent background processes.
# Usage: ./stop.sh

echo "Stopping teaching-agent stack..."

pkill -f "src.agent.tools.lecture_retriever.server" && echo "  Stopped: mcp_lecture_retriever" || echo "  Not running: mcp_lecture_retriever"
pkill -f "src.agent.tools.concept_linker.server"    && echo "  Stopped: mcp_concept_linker"    || echo "  Not running: mcp_concept_linker"
pkill -f "src.agent.tools.paper_retriever.server"   && echo "  Stopped: mcp_paper_retriever"   || echo "  Not running: mcp_paper_retriever"
pkill -f "src.agent.tools.web_search.server"        && echo "  Stopped: mcp_web_search"        || echo "  Not running: mcp_web_search"
pkill -f "src.agent.tools.figure_generator.server"  && echo "  Stopped: mcp_figure_generator"  || echo "  Not running: mcp_figure_generator"
pkill -f "uvicorn src.agent.main:app"               && echo "  Stopped: FastAPI backend"        || echo "  Not running: FastAPI backend"
pkill -f "next dev"                                 && echo "  Stopped: Next.js frontend"       || echo "  Not running: Next.js frontend"

_vllm_url=$(grep -E '^export VLLM_BASE_URL=' "$(dirname "$0")/.env" 2>/dev/null | tail -1 | cut -d= -f2-)
if echo "$_vllm_url" | grep -qE '(localhost|127\.0\.0\.1)'; then
    echo "Done. (Qdrant and Ollama left running — stop manually if needed)"
else
    echo "Done. (Qdrant left running — stop manually if needed. SV Ray cluster is external.)"
fi
