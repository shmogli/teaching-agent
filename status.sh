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

echo ""
echo "── Infrastructure ───────────────────────"
docker ps --format '{{.Names}}' | grep -q '^qdrant$' \
    && echo "  [✓] Qdrant          (localhost:6333)" \
    || echo "  [✗] Qdrant          ← DOWN"

curl -s --max-time 3 http://localhost:11434/api/tags > /dev/null 2>&1 \
    && echo "  [✓] Ollama          (localhost:11434)" \
    || echo "  [✗] Ollama          ← DOWN"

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
