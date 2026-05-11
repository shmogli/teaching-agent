Explain backpropagation at an intuitive level.# Video Backlog — Candidate URLs to Add to the Dataset

Videos listed here were surfaced during agent use — either hallucinated by the LLM
as plausible citations, or manually identified as relevant. Before adding to the
videotranscribe pipeline, verify the URL is real and the content is course-relevant.

---

## Pending Verification

| URL | Topic | Source | Status | Notes |
|---|---|---|---|---|
| https://www.youtube.com/watch?v=tIeHLnjs5U8 | RAG (Retrieval-Augmented Generation) | Hallucinated citation during agent query "What is RAG?" | ⬜ Unverified | LLM picked this URL unprompted — worth checking if it's a real and relevant video |

---

## How to Add a Verified Video to the Dataset

1. Add the URL to `/Users/shilpasarode/projects/git/videotranscribe/config/urls.txt`
2. Run transcription:
   ```bash
   cd /Users/shilpasarode/projects/git/videotranscribe
   uv run src/main.py
   ```
3. Run chunking:
   ```bash
   uv run chunking_main.py --collection videotranscribe_2026_05_05
   ```
4. Verify new chunks appear in Qdrant at `http://localhost:6333/dashboard`

---

## Status Legend

| Symbol | Meaning |
|---|---|
| ⬜ | Unverified — URL not yet checked |
| ✅ | Verified real + relevant — added to pipeline |
| ❌ | Dead link or not relevant — skip |
