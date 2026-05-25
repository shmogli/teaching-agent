#!/bin/bash
# Start the full teaching-agent stack in the background.
# Logs are written to logs/ directory.
# Usage: ./start.sh
# Stop all: ./stop.sh

cd "$(dirname "$0")"
mkdir -p logs

echo "========================================"
echo " Teaching Agent — Starting Stack"
echo "========================================"

# ── Qdrant (remote) ───────────────────────────────────────────────────────────
_qdrant_url=$(grep -E '^export QDRANT_URL=' .env 2>/dev/null | tail -1 | cut -d= -f2-)
_qdrant_url="${_qdrant_url:-http://10.0.10.58:6333}"
if curl -s --max-time 5 "$_qdrant_url/healthz" > /dev/null 2>&1; then
    echo "  [✓] Qdrant reachable  ($_qdrant_url)"
else
    echo "  [!] Qdrant NOT reachable  ($_qdrant_url) — continuing anyway"
fi

# ── LLM Backend ───────────────────────────────────────────────────────────────
_vllm_url=$(grep -E '^export VLLM_BASE_URL=' .env 2>/dev/null | tail -1 | cut -d= -f2-)
_vllm_model=$(grep -E '^export VLLM_MODEL_ID=' .env 2>/dev/null | tail -1 | cut -d= -f2-)

if echo "$_vllm_url" | grep -qE '(localhost|127\.0\.0\.1)'; then
    _ollama_base="${_vllm_url%/v1}"
    if curl -s "$_ollama_base/api/tags" > /dev/null 2>&1; then
        echo "  [✓] Ollama already running  model: $_vllm_model"
    else
        echo "  Starting Ollama..."
        ollama serve > logs/ollama.log 2>&1 &
        echo "  [PID $!] Ollama              → logs/ollama.log"
        sleep 2
    fi
else
    _ray_base="${_vllm_url%/v1}"
    if curl -s --max-time 5 "$_ray_base/health" > /dev/null 2>&1; then
        echo "  [✓] SV Ray cluster reachable  model: $_vllm_model  ($_ray_base)"
    else
        echo "  [!] SV Ray cluster NOT reachable  ($_ray_base) — continuing anyway"
    fi
fi

echo ""
echo "── MCP Servers ──────────────────────────────────────────────────────────"

uv run python -m src.agent.tools.lecture_retriever.server \
    > logs/mcp_lecture_retriever.log 2>&1 &
echo "  [PID $!] lecture_retriever  (8001) → logs/mcp_lecture_retriever.log"

uv run python -m src.agent.tools.concept_linker.server \
    > logs/mcp_concept_linker.log 2>&1 &
echo "  [PID $!] concept_linker     (8002) → logs/mcp_concept_linker.log"

uv run python -m src.agent.tools.paper_retriever.server \
    > logs/mcp_paper_retriever.log 2>&1 &
echo "  [PID $!] paper_retriever    (8003) → logs/mcp_paper_retriever.log"

uv run python -m src.agent.tools.web_search.server \
    > logs/mcp_web_search.log 2>&1 &
echo "  [PID $!] web_search         (8004) → logs/mcp_web_search.log"

uv run python -m src.agent.tools.figure_generator.server \
    > logs/mcp_figure_generator.log 2>&1 &
echo "  [PID $!] figure_generator   (8005) → logs/mcp_figure_generator.log"

echo ""
echo "── Backend & Frontend ───────────────────────────────────────────────────"

# Wait for MCP servers before starting backend
echo "  Waiting for MCP servers..."
sleep 4

uv run uvicorn src.agent.main:app --host 0.0.0.0 --port 8000 \
    > logs/backend.log 2>&1 &
echo "  [PID $!] FastAPI backend    (8000) → logs/backend.log"

sleep 2

cd src/frontend
rm -rf .next
npm run dev > ../../logs/frontend.log 2>&1 &
echo "  [PID $!] Next.js frontend   (3000) → logs/frontend.log"
cd ../..

echo ""
echo "========================================"
echo " Stack is up. Open http://localhost:3000"
echo "========================================"
echo ""
echo " Watch logs:"
echo "   tail -f logs/backend.log"
echo "   tail -f logs/mcp_lecture_retriever.log"
echo "   tail -f logs/frontend.log"
echo ""
echo " Stop everything: ./stop.sh"
