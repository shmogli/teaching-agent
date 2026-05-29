# Evaluation Framework for DSPy → RLVR Transition

## Overview

This framework measures system performance before and after RLVR (tool routing) implementation to quantify improvements.

---

## Files & Directory Structure

```
evaluation/
├── test_queries.yaml              # 25 diverse test questions
├── manual_scoring_template.yaml   # Template for human evaluation
├── results/
│   ├── baseline_20260523_*.json   # Baseline results (automated)
│   ├── baseline_20260523_*.csv    # CSV format for Excel
│   ├── baseline_20260523_*_summary.txt  # Human-readable summary
│   ├── rlvr_20260524_*.json       # RLVR results (after implementation)
│   └── ...
```

---

## Test Query Dataset

**File:** `evaluation/test_queries.yaml`

**Content:**
- 25 diverse questions covering bootcamp curriculum
- Topics: RAG, embeddings, transformers, agents, loss functions, etc.
- Difficulty levels: basic, intermediate, advanced
- Each query tagged with expected topics for reference

**Structure:**
```yaml
- id: "q001"
  query: "What is retrieval-augmented generation?"
  expected_topics: [RAG, retrieval, generation]
  difficulty: basic
```

---

## Step 1: Run Baseline Evaluation

**Command:**
```bash
uv run python scripts/evaluate_baseline.py
```

**What it does:**
1. Loads 25 test queries from `evaluation/test_queries.yaml`
2. Runs each query through the current system
3. Captures automated metrics:
   - Response time (ms)
   - Number of citations
   - Number of unique videos
   - Number of visualizations
   - Follow-up questions
4. Saves results in 3 formats:
   - **JSON:** Raw data for programmatic comparison
   - **CSV:** For Excel analysis
   - **TXT:** Human-readable summary

**Output Files:**
```
evaluation/results/baseline_20260523_203500.json
evaluation/results/baseline_20260523_203500.csv
evaluation/results/baseline_20260523_203500_summary.txt
```

**Runtime:** ~5-10 minutes (depends on Ollama/Ray speed)

---

## Step 2: Manual Scoring (5-10 Queries)

**File:** `evaluation/manual_scoring_template.yaml`

**What to score:**
- Answer Relevance (1-5)
- Citation Quality (1-5)
- Completeness (1-5)
- Clarity (1-5)
- Accuracy (1-5)

**Process:**
1. Pick 5-10 test queries (e.g., q001, q005, q010, q015, q020)
2. Run them through the system (or copy baseline output)
3. Rate each dimension 1-5
4. Calculate overall_score = average of 5 dimensions
5. Add notes explaining your scores

**Example Entry:**
```yaml
- query_id: "q001"
  query: "What is retrieval-augmented generation?"
  scores:
    answer_relevance: 4
    citation_quality: 4
    completeness: 3
    clarity: 4
    accuracy: 4
  overall_score: 3.8
  notes: "Good explanation with proper citations. Could benefit from more concrete examples."
  rater: "shilpa"
```

**Time Commitment:** ~15-30 minutes for 5-10 queries

---

## Baseline Metrics Captured

### Automated Metrics
| Metric | Description | Direction |
|--------|-------------|-----------|
| `response_time_ms` | Total time to generate response | Lower is better |
| `num_citations` | Number of lecture citations | Higher is better |
| `num_unique_videos` | Different Week/Video pairs cited | Higher is better |
| `num_visualizations` | Number of diagrams/charts generated | Higher is better |
| `num_follow_up_questions` | Related questions suggested | Higher is better |

### Manual Metrics
| Metric | Description | Scale |
|--------|-------------|-------|
| `answer_relevance` | Does response address question? | 1-5 |
| `citation_quality` | Are citations correct/helpful? | 1-5 |
| `completeness` | Does answer cover all aspects? | 1-5 |
| `clarity` | Is explanation clear? | 1-5 |
| `accuracy` | Is information factually correct? | 1-5 |

---

## Step 3: Implement RLVR

After implementing RLVR (tool routing):
1. Deploy RLVR changes
2. Run baseline evaluation again:
   ```bash
   uv run python scripts/evaluate_baseline.py
   ```
3. Save output with RLVR results

---

## Step 4: Compare Before/After

**Command:**
```bash
uv run python scripts/compare_results.py \
  evaluation/results/baseline_20260523_203500.json \
  evaluation/results/rlvr_20260524_100000.json
```

**Output:** Side-by-side comparison table with deltas

**Example Output:**
```
Metric                  Baseline        RLVR            Delta
================================================================================
Response Time (ms)      3500.0          3200.0          -300.0 (-8.6%) ✓
Citations               3.2             3.8             +0.6 (+18.8%) ✓
Unique Videos           2.1             2.5             +0.4 (+19.0%) ✓
Visualizations          1.1             1.3             +0.2 (+18.2%) ✓
Follow-up Questions     2.3             2.7             +0.4 (+17.4%) ✓
```

---

## Success Criteria (RLVR)

What improvements are we looking for after RLVR?

### Tier 1 (High Priority)
- [ ] ✓ Better tool selection (fewer wrong tools)
- [ ] ✓ Higher citation quality (more relevant citations)
- [ ] ✓ More diverse sources (more unique videos)

### Tier 2 (Nice to Have)
- [ ] Slightly faster response (fewer unnecessary tools)
- [ ] Better answer relevance (more targeted context)

### Tier 3 (Acceptable Trade-offs)
- [ ] Response time may increase slightly (more intelligent routing)

---

## Quick Start Checklist

- [ ] **Run baseline evaluation**
  ```bash
  uv run python scripts/evaluate_baseline.py
  ```
  
- [ ] **Check results**
  ```bash
  cat evaluation/results/baseline_*_summary.txt
  ```
  
- [ ] **Manual score 5-10 queries**
  - Edit `evaluation/manual_scoring_template.yaml`
  - Pick queries: q001, q005, q010, q015, q020
  - Rate on 1-5 scale
  
- [ ] **Save baseline snapshot**
  ```bash
  # Keep the results files as reference
  ls -la evaluation/results/baseline_*
  ```
  
- [ ] **After RLVR, compare**
  ```bash
  uv run python scripts/compare_results.py \
    evaluation/results/baseline_TIMESTAMP.json \
    evaluation/results/rlvr_TIMESTAMP.json
  ```

---

## Troubleshooting

### Script not found
```bash
cd /Users/shilpasarode/projects/git/teaching-agent
uv run python scripts/evaluate_baseline.py
```

### Results folder not created
```bash
mkdir -p evaluation/results
```

### Python import errors
```bash
uv sync  # Refresh dependencies
```

### System slow/hanging during evaluation
- Evaluation runs 25 queries sequentially
- Each query takes 30-60s with Ollama (slower), 5-10s with Ray
- Normal runtime: 12-25 minutes for all 25 queries

---

## Files Summary

| File | Purpose | Created | Status |
|------|---------|---------|--------|
| `test_queries.yaml` | 25 test questions | ✓ | Ready |
| `manual_scoring_template.yaml` | Scoring template | ✓ | Ready |
| `scripts/evaluate_baseline.py` | Baseline evaluation | ✓ | Ready |
| `scripts/compare_results.py` | Before/after comparison | ✓ | Ready |
| `EVALUATION_FRAMEWORK.md` | This file | ✓ | Ready |
| `evaluation/results/*.json` | Automated results | ⏳ | Running |
| `evaluation/results/*.csv` | Spreadsheet results | ⏳ | Running |

---

## Next Steps

1. **Wait for baseline evaluation to complete** (~15-20 minutes)
2. **Review summary:** `cat evaluation/results/baseline_*_summary.txt`
3. **Manually score 5-10 queries** (15-30 minutes)
4. **Document baseline metrics** for reference
5. **Implement RLVR** (when ready)
6. **Re-run evaluation** with RLVR
7. **Compare results** using `compare_results.py`
8. **Report improvements** (or identify issues)
