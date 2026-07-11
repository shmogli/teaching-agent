# Evaluation Framework — Quick Start

**Status:** Baseline evaluation running (ETA: 15-20 minutes)

---

## 📊 What Just Started

You have a **baseline evaluation running** in the background that will:
1. Test the current system on 25 diverse student questions
2. Measure: response time, citations, visualizations, follow-up questions
3. Save results in JSON, CSV, and summary formats

**Command that's running:**
```bash
uv run python scripts/evaluate_baseline.py
```

---

## 🎯 What You Now Have

### Evaluation Components (Ready to Use)

| Component | File | Purpose |
|-----------|------|---------|
| **Test Queries** | `evaluation/test_queries.yaml` | 25 diverse questions |
| **Baseline Script** | `scripts/evaluate_baseline.py` | Run current system |
| **Comparison Tool** | `scripts/compare_results.py` | Compare before/after RLVR |
| **Manual Scoring** | `evaluation/manual_scoring_template.yaml` | Rate answer quality |
| **Documentation** | `EVALUATION_FRAMEWORK.md` | Full usage guide |

---

## ⏱️ Timeline

**Right Now (while evaluation runs):**
- Baseline evaluation is running on 25 queries
- Estimated time: 15-20 minutes

**When Baseline Completes:**
- Check results: `cat evaluation/results/baseline_*_summary.txt`
- View CSV: Open `evaluation/results/baseline_*.csv` in Excel (optional)

**Before Implementing RLVR:**
- (Optional) Manually score 5-10 queries (~15-30 min)
- Save baseline snapshot as reference

**After Implementing RLVR:**
- Run evaluation again with RLVR changes
- Compare: `uv run python scripts/compare_results.py ...`
- See improvements!

---

## 📁 Where Results Go

```
evaluation/results/
├── baseline_20260523_203500.json          ← Automated metrics (JSON)
├── baseline_20260523_203500.csv           ← Spreadsheet format
└── baseline_20260523_203500_summary.txt   ← Human-readable
```

**You'll see:**
- Success rate (e.g., 24/25 successful)
- Average response time
- Average citations per query
- Average unique videos
- Any errors

---

## 🔍 What Gets Measured

### Automated Metrics
- **Response Time** — How long does the system take?
- **Citations** — How many lecture references?
- **Unique Videos** — How many different Week/Video combinations?
- **Visualizations** — How many diagrams generated?
- **Follow-up Questions** — How many related questions?

### Manual Metrics (Optional)
- **Answer Relevance** — Does it answer the question?
- **Citation Quality** — Are citations actually helpful?
- **Completeness** — Does it cover all aspects?
- **Clarity** — Is it easy to understand?
- **Accuracy** — Is information correct?

---

## ✅ Next Steps

### Immediately (When baseline finishes)
1. **Check results:**
   ```bash
   tail evaluation/results/baseline_*_summary.txt
   ```

2. **Optionally, score 5-10 queries:**
   - Edit `evaluation/manual_scoring_template.yaml`
   - Pick: q001, q005, q010, q015, q020
   - Rate each on 1-5 scale
   - Save

3. **Keep baseline results safe:**
   ```bash
   # Results auto-saved with timestamp
   ls evaluation/results/
   ```

### Before Implementing RLVR
- Decide: Do you want to implement RLVR?
- If yes: Baseline is ready for comparison

### After Implementing RLVR
- Run evaluation again (exact same command)
- Compare results:
  ```bash
  uv run python scripts/compare_results.py \
    evaluation/results/baseline_20260523_*.json \
    evaluation/results/rlvr_20260524_*.json
  ```

---

## 📊 Sample Output (What to Expect)

**Summary File (`baseline_summary.txt`):**
```
BASELINE EVALUATION SUMMARY
================================================================================

Date: 2026-05-23T20:35:42.123456
Total queries: 25
Successful: 24
Failed: 1

AVERAGE METRICS
--------
Response time: 3500ms
Citations per query: 3.2
Unique videos per query: 2.1
Visualizations per query: 1.1
Follow-up questions per query: 2.3

FAILED QUERIES
--------
q015: [error details]
```

**CSV File (for Excel):**
```
query_id,status,response_time_ms,num_citations,num_unique_videos,...
q001,success,3500,3,2,...
q002,success,4200,4,3,...
q015,error,1500,,,...
...
```

---

## 🚀 Success Criteria

### For Baseline (Done!)
- [x] 25 test questions prepared
- [x] Evaluation script working
- [x] Baseline running
- [ ] Results saved (waiting...)

### For RLVR Improvement (After Implementation)
- [ ] Response time stays reasonable (< 5 seconds)
- [ ] Citations become more relevant
- [ ] Unique videos increase (more diverse sources)
- [ ] Answer quality improves (manual scores)

---

## ❓ FAQ

**Q: How long will baseline take?**
A: ~15-20 minutes for 25 queries with Ollama. Ray cluster would be 5-10× faster.

**Q: Do I need to score manually?**
A: No, but it helps validate automated metrics. 5-10 queries takes 15-30 min.

**Q: What if a query fails?**
A: It's normal. Errors are logged and don't stop evaluation.

**Q: Can I run baseline again?**
A: Yes! Each run creates a new timestamped file, so no conflicts.

**Q: How do I compare RLVR results?**
A: Use `scripts/compare_results.py` with baseline and RLVR JSON files.

---

## 📚 More Info

- Full framework guide: [EVALUATION_FRAMEWORK.md](EVALUATION_FRAMEWORK.md)
- Implementation overview: [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)
- RLVR checklist: [RLVR_READINESS.md](RLVR_READINESS.md)
- All metrics: [DSPY_METRICS.md](DSPY_METRICS.md)

---

## 🎯 You're Ready!

**Status: BASELINE EVALUATION RUNNING** ⏳

Check back in 15-20 minutes to see results. In the meantime:
- Review the evaluation framework docs
- Plan your RLVR implementation
- Prepare for comparison testing
