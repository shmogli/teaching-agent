# RLVR Data Preparation — What to Capture Before Implementation

**Purpose:** Prepare ground truth data for training the tool router (RLVR phase)

---

## 📊 What RLVR Needs to Learn

RLVR = Routing which tools are best for which queries

**To train this, we need:**
1. Query characteristics (topic, difficulty, type)
2. Tool effectiveness per query (which tools actually help?)
3. Metrics per tool per query (citation quality, relevance, etc.)
4. Ground truth: best tools for each query

---

## 🎯 Data to Capture NOW (Before RLVR)

### 1. **Per-Query Baseline Metrics** (MUST HAVE)

Update your test queries with detailed performance data:

```yaml
# File: evaluation/per_query_metrics.yaml

- query_id: "q001"
  query: "What is RAG and how does it work?"
  baseline_metrics:
    response_time_ms: 63589
    num_citations: 3
    citation_quality: 4.5  # 1-5 manual score
    answer_relevance: 4.0   # 1-5 manual score
    coverage: 0.85          # % of key concepts covered
  current_tools: [lecture_retriever]
  gold_tools: [lecture_retriever, concept_linker]  # ← What SHOULD be used
  tool_effectiveness:
    - tool: lecture_retriever
      helps: true
      impact: high
    - tool: concept_linker
      helps: true
      impact: medium
    - tool: paper_retriever
      helps: false
      impact: none
```

### 2. **Tool Classification Labels** (MUST HAVE)

For each training example, specify which tools are most helpful:

```yaml
# Update examples.yaml with gold_tools field

- query: "What is RAG?"
  subqueries: [...]
  tool_hints: [lecture_retriever]           # Current (LLM-generated)
  gold_chunk_ids: [...]
  
  # NEW FIELDS FOR RLVR:
  gold_tools: [lecture_retriever, concept_linker]  # Ground truth
  tools_per_subquery:
    - subquery: "What does RAG stand for?"
      best_tools: [lecture_retriever]
    - subquery: "How does retrieval work?"
      best_tools: [lecture_retriever, paper_retriever]
    - subquery: "What are advantages/disadvantages?"
      best_tools: [lecture_retriever, concept_linker]
```

### 3. **Query Metadata** (SHOULD HAVE)

Add characteristics that help the router learn patterns:

```yaml
# Add to examples.yaml or separate file

- query_id: "q001"
  query: "What is RAG?"
  metadata:
    difficulty: basic
    topic: RAG
    topic_category: retrieval_augmentation
    requires_comparison: false
    requires_papers: false
    requires_visualization: true
    concept_count: 3
    is_definition: true
    is_algorithm: false
    is_comparison: false
    requires_current_info: false  # Does it need web search?
```

### 4. **Baseline Per-Query Report** (NICE TO HAVE)

Create detailed report of how each query performs:

```
File: evaluation/per_query_baseline_report.txt

Query q001: "What is RAG?"
  Response Time: 63.6s
  Citations Retrieved: 3
  Citation Quality: 4.5/5
  Answer Relevance: 4.0/5
  Coverage: 85%
  Current Tools: [lecture_retriever]
  Suggested Tools: [lecture_retriever, concept_linker]
  Potential Improvement: Add concept_linker for better definitions

Query q002: "How do embeddings work?"
  Response Time: 57.5s
  Citations Retrieved: 3
  Citation Quality: 4.0/5
  Answer Relevance: 4.2/5
  Coverage: 82%
  Current Tools: [lecture_retriever, concept_linker]
  Assessment: Good, using both lecture and concept tools
  ...
```

---

## 📝 Simple Template to Add to examples.yaml

Add these fields to each of your 30 examples:

```yaml
- query: "What is RAG and how does it work?"
  subqueries:
    - "What does RAG stand for and what problem does it solve?"
    - "How does retrieval work in a RAG system?"
  tool_hints: [lecture_retriever]
  gold_chunk_ids: [W07_V03_C208, ...]
  
  # NEW: Add these fields for RLVR training
  gold_tools: [lecture_retriever]  # Best tools for this query
  query_type: definition           # definition, comparison, algorithm, etc.
  difficulty: basic                # basic, intermediate, advanced
  requires_papers: false
  requires_visualization: true
  requires_comparison: false
  citation_quality_baseline: 4.2   # Manual score (1-5)
```

---

## 🔧 Quick Action Plan (Before RLVR)

### Step 1: Minimal (30 minutes)
```
For each of your 30 examples:
  □ Identify best tools → gold_tools field
  □ Assign query_type (definition/comparison/algorithm/etc)
  □ Assign difficulty (basic/intermediate/advanced)
  
Creates: Enhanced examples.yaml with RLVR metadata
```

### Step 2: Better (1-2 hours)
```
□ Score 10 queries manually (citation quality, relevance)
□ Add query metadata (requires_papers, requires_visualization, etc)
□ Create per_query_baseline_report.txt
  
Creates: Detailed baseline for comparison after RLVR
```

### Step 3: Ideal (3-4 hours)
```
□ Score all 30 queries manually
□ Add all metadata fields
□ Create detailed per_query_baseline_report.txt
□ Create tool_effectiveness labels for each query
  
Creates: Complete training data for RLVR router
```

---

## 🎯 What to Capture from Baseline Evaluation

Use your baseline results to fill in:

```yaml
- query_id: "q001"
  baseline_from_eval:
    response_time_ms: 63589          # From baseline_*.json
    current_tools_used: [lecture_retriever]
    current_performance: {
      citations: 3,
      relevance_score: 4.0,           # Manual or automatic
      completeness: 0.85
    }
```

---

## 📋 Enhanced examples.yaml Structure (Recommended)

```yaml
- query: "What is RAG and how does it work?"
  subqueries:
    - "What does RAG stand for and what problem does it solve?"
    - "How does retrieval work in a RAG system?"
  tool_hints: [lecture_retriever]  # Current hints (DSPy-generated)
  gold_chunk_ids: [W07_V03_C208, ...]
  
  # ===== NEW FIELDS FOR RLVR =====
  gold_tools: [lecture_retriever]   # Best tools for this query
  query_type: definition             # Type of question
  difficulty: basic                  # Complexity level
  topic: RAG                         # Main topic
  
  # Query characteristics
  requires_papers: false
  requires_visualization: true
  requires_comparison: false
  requires_current_info: false
  
  # Baseline performance metrics
  baseline_metrics:
    response_time_ms: 63589
    num_citations: 3
    citation_quality: 4.2  # Manual score 1-5
    relevance: 4.0
    completeness: 0.85
  
  # Tool effectiveness
  tool_effectiveness:
    - tool: lecture_retriever
      helps: true
      impact: high
      why: "Provides direct definitions and examples"
    - tool: concept_linker
      helps: true
      impact: medium
      why: "Could help with related concepts"
```

---

## 🚀 What This Enables for RLVR

**With this data, you can:**

1. **Train a classifier** that predicts best tools for new queries
   - Input: Query text + metadata
   - Output: [tool1, tool2, ...]

2. **Measure improvement** after implementing RLVR
   - Before: Response time 63s, citations 3, quality 4.2
   - After: Response time 55s, citations 4, quality 4.6
   - Show: Tool routing improved quality by X%

3. **Validate with test set** (25 test queries)
   - Run same queries with RLVR
   - Compare metrics
   - Prove improvement

4. **Learn tool patterns**
   - "Definition questions need concept_linker"
   - "Comparison questions need paper_retriever"
   - "Recent topics need web_search"

---

## 📊 Recommended: Minimal Prep (30 minutes)

If you're short on time, just add these fields to examples.yaml:

```yaml
gold_tools: [...]           # Best tools (required for RLVR)
query_type: definition      # Question type
difficulty: basic           # Complexity
requires_papers: false      # Metadata
requires_visualization: true
```

This is enough to train a basic tool router.

---

## 💡 Why Capture This Now?

1. **You have the data ready** — All 30 examples
2. **Easy to add** — Just annotate what you know
3. **Needed for RLVR** — Can't train router without labels
4. **Enables comparison** — Baseline metrics for before/after
5. **Future-proof** — Good data practices

---

## 📝 Template to Copy/Paste

Add to each example in examples.yaml:

```yaml
  # RLVR training data
  gold_tools: [lecture_retriever]
  query_type: definition
  difficulty: basic
  requires_papers: false
  requires_visualization: true
  requires_comparison: false
  requires_current_info: false
  citation_quality_baseline: 4.2
```

---

## ✅ Checklist Before Implementing RLVR

- [ ] **Baseline evaluation complete** ✓ (Already done)
- [ ] **gold_tools added to all 30 examples** (10-30 min)
- [ ] **Query metadata added** (5-10 min)
- [ ] **Per-query baseline metrics captured** (5-10 min)
- [ ] **Manual quality scores for 5-10 queries** (15-30 min)

**Total time: 30 minutes to 1.5 hours**

**Result: Ready to train RLVR router** ✓

---

## 🎯 Bottom Line

**Minimal (must have):** Add `gold_tools` field to examples.yaml  
**Better (should have):** Add query metadata + difficulty  
**Ideal (nice to have):** Manual quality scores for all queries  

Pick what fits your timeline. Even the minimal version enables you to train a tool router!

---

## 📚 Files to Create/Update

| File | Status | Time |
|------|--------|------|
| examples.yaml (add gold_tools) | TODO | 10 min |
| examples.yaml (add metadata) | TODO | 10 min |
| per_query_baseline_report.txt | TODO | 10 min |
| manual_scores.yaml | TODO | 30 min |

**Total: 30-60 minutes to be fully ready for RLVR** ⏱️
