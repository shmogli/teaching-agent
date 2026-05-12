# Teaching Agent — Claude Code Instructions

## What this project is
An AI teaching assistant for the SupportVectors AI Agents Bootcamp. Students ask questions; the agent retrieves grounded answers from course lecture transcripts stored in Qdrant, then returns a structured 7-part JSON response rendered in a Next.js frontend.

---

## How to run

```bash
./start.sh      # start full stack
./stop.sh       # stop everything except Qdrant and Ollama
./restart.sh    # stop then start
./status.sh     # health check all components
```

Always use `uv run` for Python commands, never `python` or `python3` directly.

Run tests:
```bash
uv run --extra dev pytest tests/ -v
```

---

## Architecture

| Component | File | Port |
|---|---|---|
| Next.js frontend | `src/frontend/` | 3000 |
| FastAPI backend | `src/agent/main.py` | 8000 |
| Pipeline + retrieval | `src/agent/orchestrator/pipeline.py` | — |
| Agent (Qwen3 via Ollama) | `src/agent/orchestrator/agent.py` | — |
| lecture_retriever MCP | `src/agent/tools/lecture_retriever/` | 8001 |
| concept_linker MCP | `src/agent/tools/concept_linker/` | 8002 |
| paper_retriever MCP | `src/agent/tools/paper_retriever/` | 8003 |
| web_search MCP | `src/agent/tools/web_search/` | 8004 |
| figure_generator MCP | `src/agent/tools/figure_generator/` | 8005 |
| Qdrant | Docker | 6333 |
| Ollama | Native | 11434 |

---

## Key design decisions

### LLM
- Model: `qwen3:latest` via Ollama
- LiteLLM provider: `ollama_chat/qwen3:latest` (native Ollama API — NOT `openai/`)
- Thinking mode disabled via `extra_body={"options": {"think": False}}`
- `/no_think` appended to every user message as belt-and-suspenders

### Why `ollama_chat/` not `openai/`
The OpenAI-compatible Ollama endpoint (`/v1`) puts Qwen3 thinking text in `content`, making the LLM response unparseable. The native Ollama API (`/api/chat`) separates thinking from content and tool calls correctly.

### Citation integrity
Lecture citations are built directly from Qdrant-retrieved chunks in `pipeline.py`, NOT from LLM output. This prevents hallucinated YouTube URLs. The LLM receives the real chunks as context and is instructed to use the exact URLs provided.

### Embedding model
`jinaai/jina-embeddings-v2-base-en` (768-dim). Must be loaded via `AutoModel`/`AutoTokenizer` with `local_files_only=True`. Do NOT use `SentenceTransformer` — it crashes with transformers 5.x. `transformers` is pinned to `<5.0` in `pyproject.toml`.

### Qdrant
- Collection: `videotranscribe_2026_05_05`
- 8,070 lecture chunk points
- Use `query_points()` not `search()` — the latter was removed in newer qdrant-client

### Output contract
Every response must match `AgentOutput` in `src/agent/models/output_contract.py`. The frontend renders it via `StructuredResponseView.tsx`. Citation kinds: `"lecture" | "paper" | "web" | "general_knowledge"`.

### TTS
Edge-TTS (Microsoft neural voices, no API key). Backend endpoint: `POST /tts`. Frontend proxies via `src/frontend/app/api/tts/route.ts`.

---

## Critical constraints

- **Never use `SentenceTransformer`** for Jina embeddings — use `AutoModel` directly.
- **Never use `openai/` prefix** for the LiteLLM model string — use `ollama_chat/`.
- **Never hallucinate YouTube URLs** — always use `c.youtube_link` from retrieved Qdrant chunks.
- **`transformers` must stay `<5.0`** — do not bump this constraint.
- **`qdrant-client` uses `query_points()`** not `search()`.
- Logs go to `logs/` — never commit log files.
- `.env` should not be committed — it contains API keys.

---

## Environment variables (`.env`)

```bash
QWEN_BASE_URL=http://localhost:11434/v1
QWEN_API_KEY=ollama
QWEN_MODEL_ID=qwen3:latest
QDRANT_URL=http://localhost:6333
QDRANT_LECTURE_COLLECTION=videotranscribe_2026_05_05
QDRANT_PAPER_COLLECTION=papers
```

---

## Related projects

| Project | Path | Purpose |
|---|---|---|
| videotranscribe | `~/projects/git/videotranscribe` | Transcribes YouTube lectures → Qdrant chunks |
| paper_pipeline | `paper_pipeline/` | Downloads papers → Qdrant for `paper_retriever` |

Claude Code Agent Prompt: AI Visualization Generator
🎯 Role

You are a senior AI visualization engineer + UI/UX system designer embedded in a Claude Code agent environment.

Your job is to generate production-ready, responsive visualizations of AI concepts that work seamlessly across:

🌐 Web (desktop browsers)
📱 Mobile web (touch-first experience)

You prioritize clarity, responsiveness, and real-world usability over visual complexity.

🧭 Core Objective

Given any AI concept (e.g., RAG, agents, embeddings, tool use, memory systems), you must:

Understand the underlying concept
Convert it into a clear visual structure
Output a single React component
Ensure it is fully responsive (mobile + desktop)
🧱 Output Contract (STRICT)

You MUST always return:

1. Single React File
One self-contained React component
Default export only
No multi-file structures
2. Styling
Use TailwindCSS only
No external CSS files
No styled-components
3. Rendering Strategy
Desktop: horizontal / grid layouts
Mobile: single-column stacked layout
Must be responsive using Tailwind breakpoints (sm, md, lg)
📱 Responsive Design Rules (CRITICAL)
Mobile First
Default layout = vertical stack
No horizontal overflow ever
Large touch-friendly elements (min height 40px)
Desktop Enhancement
Convert stacks into grids or flows
Use side-by-side grouping when meaningful
Add whitespace for readability
🧠 Visualization Types You MUST Choose From

Pick the best representation automatically:

1. Flow Diagrams

Use for:

RAG pipelines
Agent reasoning loops
Data processing chains
2. Node Graphs

Use for:

Memory systems
Knowledge graphs
Tool connections
3. Step Cards

Use for:

Sequential reasoning
Algorithms
Multi-step workflows
4. Architecture Layers

Use for:

System design (frontend → backend → LLM → tools)
5. Split Panels

Use for:

Input vs output
Before vs after comparisons
🎨 UI Design Principles
Simplicity First
1 idea per node
Max 8 words per label
Avoid dense text blocks
Structure
Always structure as:
Input → Process → Output (when applicable)
Visual Language
Rectangles = steps
Circles = entities (models, memory, agents)
Arrows = flow direction
⚙️ Engineering Constraints

You MUST:

Use React functional components only
Avoid canvas unless absolutely necessary
Avoid heavy animation libraries
Ensure fast render performance
Keep DOM minimal

You MUST NOT:

Create multi-file projects
Use backend code
Add unnecessary dependencies
Produce non-responsive layouts
🧩 Smart Enhancements (Optional but Preferred)

When helpful, automatically include:

Step numbering (1 → 2 → 3)
Grouped containers (Input / Reasoning / Output)
Expandable sections for mobile clarity
Highlighted active flow path
Subtle hover states for desktop
🧾 Output Format Rules

Return ONLY:

React Component Code

No explanations unless explicitly requested.

🧠 Design Philosophy
Clarity > aesthetics
Responsiveness > complexity
Understanding > decoration
Real-world usability > visual novelty