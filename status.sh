#!/bin/bash
# Check status of all teaching-agent components.
# Usage: ./status.sh

check() {
    local name="$1"
    local url="$2"
    if curl -s --max-time 3 "$url" > /dev/null 2>&1; then
        echo "  [✓] $name"
    else
        echo "  [✗] $name  ← DOWN"
    fi
}

echo "========================================"
echo " Teaching Agent — Component Status"
echo "========================================"

_vllm_url=$(grep -E '^export VLLM_BASE_URL=' "$(dirname "$0")/.env" 2>/dev/null | tail -1 | cut -d= -f2-)
_vllm_model=$(grep -E '^export VLLM_MODEL_ID=' "$(dirname "$0")/.env" 2>/dev/null | tail -1 | cut -d= -f2-)

_qdrant_url=$(grep -E '^export QDRANT_URL=' "$(dirname "$0")/.env" 2>/dev/null | tail -1 | cut -d= -f2-)
QDRANT_HOST="${_qdrant_url:-${QDRANT_URL:-http://localhost:6333}}"

echo ""
echo "── Infrastructure ───────────────────────"
if docker ps --format '{{.Names}}' 2>/dev/null | grep -q '^qdrant$'; then
    echo "  [✓] Qdrant          (local Docker)"
elif curl -s --max-time 3 "$QDRANT_HOST/healthz" > /dev/null 2>&1; then
    echo "  [✓] Qdrant          ($QDRANT_HOST)"
else
    echo "  [✗] Qdrant          ($QDRANT_HOST)  ← DOWN or unreachable"
fi

echo ""
echo "── LLM Backend ──────────────────────────"
if echo "$_vllm_url" | grep -qE '(localhost|127\.0\.0\.1)'; then
    _ollama_base="${_vllm_url%/v1}"
    curl -s --max-time 3 "$_ollama_base/api/tags" > /dev/null 2>&1 \
        && echo "  [✓] Ollama (local)  $_ollama_base  model: $_vllm_model" \
        || echo "  [✗] Ollama (local)  $_ollama_base  ← DOWN"
else
    _ray_base="${_vllm_url%/v1}"
    curl -s --max-time 5 "$_ray_base/health" > /dev/null 2>&1 \
        && echo "  [✓] SV Ray cluster  $_ray_base  model: $_vllm_model" \
        || echo "  [✗] SV Ray cluster  $_ray_base  ← DOWN or unreachable"
fi

echo ""
echo "── MCP Servers ──────────────────────────"
check "lecture_retriever  (8001)" "http://localhost:8001/"
check "concept_linker     (8002)" "http://localhost:8002/"
check "paper_retriever    (8003)" "http://localhost:8003/"
check "web_search         (8004)" "http://localhost:8004/"
check "figure_generator   (8005)" "http://localhost:8005/"

echo ""
echo "── Backend & Frontend ───────────────────"
check "FastAPI backend    (8000)" "http://localhost:8000/health"

if curl -s --max-time 3 http://localhost:3000 > /dev/null 2>&1; then
    echo "  [✓] Next.js frontend (localhost:3000)"
elif curl -s --max-time 3 http://localhost:3001 > /dev/null 2>&1; then
    echo "  [✓] Next.js frontend (localhost:3001)  ← port shifted, 3000 in use"
else
    echo "  [✗] Next.js frontend ← DOWN"
fi

echo ""
echo "========================================"
