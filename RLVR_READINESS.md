# RLVR Implementation Readiness Checklist

## Current State (DSPy + Multi-Query Retrieval)

### ✅ HAVE
- [x] DSPy query decomposition working
- [x] Multi-query retrieval (6-9 chunks per query)
- [x] 30 labeled training examples with gold_chunk_ids
- [x] Retrieval accuracy metric (67-82%)
- [x] Optimized decomposer deployed (auto-loads)
- [x] Auto-fallback to Ollama working
- [x] Backend responding with full AgentOutput

### ⚠️ MISSING FOR RLVR MEASUREMENT

---

## 1. BASELINE METRICS (MUST HAVE)

### End-to-End Answer Quality
- [ ] **Answer Relevance Score** — How well does the answer address the question?
  - Automated: BLEU/ROUGE vs gold answers? 
  - Manual: Human rater scale (1-5)
  
- [ ] **Citation Accuracy** — Are citations correct and helpful?
  - Metric: % of citations that actually answer the question
  - Tracking: citation_accuracy per query
  
- [ ] **Diversity of Retrieved Chunks** — How many different videos/weeks?
  - Metric: # unique (week, video) pairs per query
  - Tracking: chunk_diversity per query

- [ ] **Coverage** — Do retrieved chunks cover all aspects of the question?
  - Metric: % of gold_chunk_ids found
  - (Already have this from DSPy optimizer)

### Current System Baseline
```
Metrics to capture NOW (before RLVR):
- Query: string
- decomposed_subqueries: list
- num_chunks_retrieved: int
- num_unique_videos: int
- retrieval_accuracy: float (0-1)
- answer_relevance: float (0-1)  [manual or auto]
- citation_quality: float (0-1)  [manual or auto]
- response_latency: float (seconds)
- tool_hints_used: list
```

---

## 2. TEST DATASET (MUST HAVE)

### Need: Representative Student Questions
- [ ] **Size:** 20-50 diverse questions (covers bootcamp topics)
- [ ] **Format:** Same structure as training examples
  ```yaml
  - query: "Can RAG work with unstructured data?"
    expected_topics: [RAG, data_formats]
    gold_chunk_ids: [W07_V03_C100, ...]
    manual_answer_rating: 4  # 1-5 scale
  ```
- [ ] **Coverage:** All 30 topics from training examples
- [ ] **Difficulty:** Mix of basic, intermediate, advanced

**Current situation:** 
- Training set: 24 examples (used for optimization)
- Test set: 6 examples (used for delta measurement)
- **Need:** Separate eval set (20-50 examples) for before/after RLVR comparison

---

## 3. EVALUATION FRAMEWORK (SHOULD HAVE)

### Automated Metrics Script
```python
# scripts/evaluate_system.py
def evaluate_query(query, agent_output) -> dict:
    return {
        'query': query,
        'subqueries': agent_output.keywords,  # or decomposed subqueries
        'num_chunks': len(agent_output.citations),
        'num_videos': len(set(c.video for c in agent_output.citations)),
        'citation_accuracy': score_citations(agent_output.citations),
        'answer_relevance': score_relevance(agent_output.summary, query),
        'latency_ms': response_time,
        'tools_used': agent_output.tools
    }

def batch_evaluate(test_queries: list) -> DataFrame:
    results = []
    for q in test_queries:
        result = evaluate_query(q)
        results.append(result)
    return pd.DataFrame(results)
```

### Manual Evaluation Template
```yaml
# evaluation/manual_scores.yaml
- query_id: "q001"
  query: "What is RAG?"
  system_output: {...}
  human_scores:
    relevance: 4        # 1-5
    citation_quality: 5 # 1-5
    completeness: 4     # 1-5
    notes: "Good coverage, minor gaps"
```

---

## 4. RLVR SPECIFICS (NICE TO HAVE BEFOREHAND)

### Tool Classification Labels
- [ ] For each training example, label which tools are **most helpful**
  ```yaml
  - query: "What is RAG?"
    gold_tools: [lecture_retriever, concept_linker]  # ← add this
    # vs current tool_hints (LLM-generated, not optimized)
  ```

- [ ] Create tool router training data (20+ examples)
  ```yaml
  - query: "Compare RAG with fine-tuning"
    best_tools: [lecture_retriever, paper_retriever]
    wrong_tools: [figure_generator]
  ```

### Tool Usage Tracking
- [ ] Log which tools are called for each query
- [ ] Track tool success rate (did the tool help?)
- [ ] Correlate tools with answer quality

---

## 5. COMPARISON INFRASTRUCTURE (NICE TO HAVE)

### A/B Testing Setup
```python
# Compare: System without RLVR vs System with RLVR
# On same test queries

queries = load_test_queries(20)

results_baseline = []
for q in queries:
    output = run_query_baseline(q)  # Current system
    results_baseline.append(evaluate(output))

results_rlvr = []
for q in queries:
    output = run_query_with_rlvr(q)  # With RLVR
    results_rlvr.append(evaluate(output))

# Compare
delta = compare_results(results_baseline, results_rlvr)
print(f"RLVR improvement: {delta}")
```

### Metrics Dashboard
- [ ] Track metrics over time
- [ ] Before/after RLVR comparison view
- [ ] Tool usage breakdown by query type

---

## CHECKLIST: WHAT TO DO NOW

### HIGH PRIORITY (Do before RLVR)
- [ ] **Create evaluation dataset** (20-50 test questions)
- [ ] **Run baseline evaluation** on current system
  ```bash
  uv run python scripts/evaluate_system.py \
    --queries evaluation/test_queries.yaml \
    --output evaluation/baseline_results.json
  ```
- [ ] **Save baseline metrics** as reference point
- [ ] **Document what "good" looks like** (answer relevance scale, citation quality rubric)

### MEDIUM PRIORITY
- [ ] **Manual scoring template** (for human evaluation)
- [ ] **Tool classification labels** (for RLVR training)
- [ ] **Automated quality scorer** (or rubric for manual scoring)

### OPTIONAL BUT USEFUL
- [ ] A/B testing harness (to compare before/after)
- [ ] Metrics dashboard (to visualize improvements)
- [ ] Failure case analysis (what queries don't work well now?)

---

## MINIMAL VIABLE SETUP FOR RLVR MEASUREMENT

**At minimum, you need:**
1. Test query dataset (20-30 questions)
2. Baseline evaluation run (current system performance)
3. Simple metric: citation_accuracy + answer_relevance
4. Before/after comparison script

**You can then measure:**
- "After adding RLVR tool routing, citation_accuracy improved from X% to Y%"
- "Tool selection improved from random (5 tools/query) to targeted (2.5 tools/query)"

---

## RECOMMENDATION

Before implementing RLVR:
1. ✅ Run `scripts/evaluate_system.py` on 20 test queries
2. ✅ Capture baseline metrics to `evaluation/baseline_results.json`
3. ✅ Manually score 5 queries (answer relevance, citation quality)
4. ✅ Document expectations for RLVR improvement

Then after RLVR:
5. Run same eval on same queries
6. Compare results
7. Show improvement (or identify regressions)
