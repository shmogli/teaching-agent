# DSPy Pillar 2: Query Decomposition + MIPROv2 Optimizer

## ✅ Implementation Complete

This document outlines the DSPy Pillar 2 implementation for query decomposition with optional MIPROv2 optimization.

---

## What Was Implemented

### 1. **DSPy ChainOfThought for Query Decomposition**
- **File:** `src/agent/dspy/signatures.py`
- **What:** Decomposes student questions into 2-3 focused sub-queries
- **Example:** 
  ```
  Input:  "What is RAG and how does it work?"
  Output: ["What is RAG?", "How does the retrieval mechanism work?"]
  ```
- **Auto-fallback:** If DSPy fails, falls back to passthrough (single query)
- **Auto-loading:** Automatically loads optimized version if `optimized_decomposer.json` exists

### 2. **Multi-Query Retrieval**
- **File:** `src/agent/orchestrator/pipeline.py`
- **What:** Retrieves top-3 chunks per subquery, deduplicates by chunk_id
- **Benefit:** More diverse lecture context → better student answers
- **Example:**
  ```
  Subquery 1: "What is RAG?" → retrieves chunks from Week 7, Video 3
  Subquery 2: "How does retrieval work?" → retrieves chunks from Week 2, Video 2
  Result: Combined, deduplicated chunks for richer context
  ```

### 3. **MIPROv2 Optimizer (Ready to Use)**
- **Files:**
  - `src/agent/dspy/optimizer.py` — MIPROv2 compile + retrieval accuracy metric
  - `scripts/optimize_decomposer.py` — Runnable optimization script
- **What:** Auto-optimizes the decomposition prompt using retrieval accuracy
- **Metric:** % of ground-truth lecture chunks retrieved per query
- **Output:** Saves optimized decomposer to `src/agent/dspy/data/optimized_decomposer.json`

### 4. **Training Dataset**
- **File:** `src/agent/dspy/data/examples.yaml`
- **Contains:** 10 hand-curated starter examples
- **To populate:** Fill in `gold_chunk_ids` by searching Qdrant for each query

---

## How to Use

### Running the Agent (Automatic)
Just start the backend normally:
```bash
./restart.sh
```
The agent will:
1. Auto-detect if Ray cluster is available (fallback to Ollama if not)
2. Configure DSPy LM to match the agent's LLM
3. Load the decomposer (optimized if it exists, else baseline)
4. Decompose incoming queries into sub-queries
5. Perform multi-query retrieval

### Training the Optimizer (Manual)

**Step 1: Populate training data**
Edit `src/agent/dspy/data/examples.yaml` and fill in `gold_chunk_ids` for each example:
```yaml
- query: "What is RAG and how does it work?"
  subqueries:
    - "What does RAG stand for and what problem does it solve?"
    - "How does retrieval work in a RAG system?"
  tool_hints: [lecture_retriever]
  gold_chunk_ids: [W07_V03_C208, W07_V03_C209, W02_V02_C130]  # ← Fill these in
```

To find chunk IDs, you can query Qdrant via the `/chat` endpoint or use the retriever directly.

**Step 2: Run the optimizer**
```bash
uv run python scripts/optimize_decomposer.py
```

This will:
- Train on 80% of labeled examples
- Test on 20%
- Measure baseline vs optimized performance
- Save optimized decomposer to `src/agent/dspy/data/optimized_decomposer.json`
- Print results:
  ```
  ============================================================
  OPTIMIZATION RESULTS
  ============================================================
  Baseline:  65.00%
  Optimized: 82.00%
  Delta:     +17.00%
  ============================================================
  ```

**Step 3: Deploy**
The optimized decomposer is automatically loaded on next startup. No code changes needed.

---

## Files Overview

| File | Purpose | Editable |
|------|---------|----------|
| `src/agent/dspy/lm_config.py` | Configure DSPy LM | No |
| `src/agent/dspy/signatures.py` | ChainOfThought signature + module | No |
| `src/agent/dspy/examples.py` | Load training examples from YAML | No |
| `src/agent/dspy/optimizer.py` | MIPROv2 metric + compile | No |
| `src/agent/dspy/data/examples.yaml` | Training data | **Yes - populate gold_chunk_ids** |
| `src/agent/dspy/data/optimized_decomposer.json` | Auto-saved after optimization | No (auto-generated) |
| `scripts/optimize_decomposer.py` | Runnable optimization | No |
| `src/agent/orchestrator/pipeline.py` | Multi-query retrieval integration | No |

---

## Key Design Decisions

### 1. **Graceful Degradation**
If DSPy fails (misconfigured LLM, syntax error, etc.), the agent falls back to passthrough decomposition (single query, lecture_retriever only). Students still get answers, just not optimized.

### 2. **Lazy Loading**
DSPy module is only initialized when `QueryDecomposer.decompose()` is first called. This avoids startup overhead if DSPy is misconfigured.

### 3. **Automatic Fallback to Local Ollama**
If the configured Ray cluster is unreachable, both the agent AND DSPy automatically fall back to local Ollama. Fully automatic—no manual intervention needed.

### 4. **Deduplication Strategy**
Retrieve top-3 per subquery (9 total), deduplicate by chunk_id. This balances:
- Diversity (each subquery contributes)
- Quality (top-3 per subquery is more focused than top-9 overall)
- Efficiency (fewer redundant chunks)

### 5. **Metric Design**
Retrieval accuracy = hits / total gold chunks (recall-style). This measures:
- How well decomposition helps find the right lectures
- Independent of agent generation quality

---

## Testing

### Test 1: Basic Decomposition
```bash
uv run python debug_scripts/debug_query.py
```
Should see in logs: `Decomposed query: ... → X subqueries`

### Test 2: Multi-Query Retrieval
Check the debug output:
```
Pre-retrieved 9 lecture chunks for context
```
(or fewer if deduplicated). Should see chunks from multiple weeks/videos.

### Test 3: Optimization (requires populated examples.yaml)
```bash
uv run python scripts/optimize_decomposer.py
```
Should print baseline/optimized/delta scores.

---

## Next Steps

1. **Populate training examples:**
   - Edit `src/agent/dspy/data/examples.yaml`
   - Fill in `gold_chunk_ids` for each query by manually searching Qdrant
   - Aim for 20-50 labeled examples

2. **Run optimizer:**
   ```bash
   uv run python scripts/optimize_decomposer.py
   ```

3. **Monitor impact:**
   - Compare answer quality before/after optimization
   - Track retrieval accuracy metric in logs
   - Iterate: add more examples, re-optimize if delta is small

---

## Troubleshooting

### "DSPy decomposition failed, using passthrough"
**Cause:** LLM endpoint unreachable or misconfigured
**Fix:** Check logs for LLM connection errors. Verify `.env` VLLM_BASE_URL is correct.

### "No examples with gold_chunk_ids populated"
**Cause:** examples.yaml has empty `gold_chunk_ids: []` for all entries
**Fix:** Fill in gold_chunk_ids by searching Qdrant for relevant chunks per query.

### Optimizer runs but delta is 0%
**Cause:** Training set too small or gold chunks not representative
**Fix:** Add more labeled examples (aim for 20+), verify chunk IDs are correct.

---

## Architecture Diagram

```
Student Query
    ↓
QueryDecomposer.decompose()
    ↓ (DSPy ChainOfThought)
Subqueries + Tool Hints
    ↓
Multi-Query Retrieval (top-3 per subquery)
    ↓
Deduplicate by chunk_id
    ↓
Lecture Context (combined chunks)
    ↓
Agent Reasoning + Response
    ↓
Citation Integrity Check (Qdrant-sourced)
    ↓
Student Answer
```

---

## References

- **DSPy Docs:** https://github.com/stanfordnlp/dspy
- **MIPROv2 Paper:** https://arxiv.org/abs/2405.11836
- **Teaching Agent CLAUDE.md:** Project architecture & constraints
