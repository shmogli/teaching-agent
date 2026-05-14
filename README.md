# Teaching Agent

A conversational AI teaching assistant grounded in Asif's course lectures. Not a search engine — an agent that reasons, decomposes complex questions, visualizes concepts, and synthesizes structured answers from course material and external context.

## Overview

The Teaching Agent is built on four pillars:

1. **Tools & MCP** — five independently-deployable MCP servers for retrieval, concept linking, paper search, web search, and diagram generation
2. **Prompt Optimization (DSPy)** — query decomposition optimized via DSPy ChainOfThought; measured delta over hand-written baseline
3. **Orchestration** — hierarchical ReAct loop via Google ADK; Qwen-2.5 7B Instruct as the LLM backend via LiteLLM
4. **Fine-Tuning (RLVR + GRPO)** — Qwen-2.5 7B + LoRA fine-tuned for tool-call routing accuracy; binary reward signal on 100 Q&A pairs

## Architecture

```mermaid
flowchart TD
    User([Student Browser]) --> FE["Next.js Frontend\nlocalhost:3000"]
    FE -->|POST /chat| BE["FastAPI Backend\nlocalhost:8000"]
    BE --> Agent["ADK LlmAgent\norchestrator/agent.py"]

    Agent --> LLM{"LLM Backend\nauto-detected from .env"}
    LLM -->|"QWEN_BASE_URL = localhost"| Ollama["Ollama — local dev\nollama_chat/qwen3:latest\nlocalhost:11434"]
    LLM -->|"QWEN_BASE_URL = remote IP"| Ray["SV Ray Cluster — production\nopenai/Qwen3.5-27B\n10.0.10.66:8123"]

    Agent --> MCP1["lecture_retriever :8001"]
    Agent --> MCP2["concept_linker    :8002"]
    Agent --> MCP3["paper_retriever   :8003"]
    Agent --> MCP4["web_search        :8004"]
    Agent --> MCP5["figure_generator  :8005"]

    MCP1 --> Qdrant[("Qdrant\n10.0.10.58:6333")]
    MCP3 --> Qdrant

    Agent -->|"AgentOutput (7-part JSON)"| BE
```

### Query flow

```
User Query
  → pipeline.py: QueryDecomposer (DSPy) → sub-queries
  → agent.py (ADK ReAct loop):
      Thought → Act (MCP tools) → Observe → Synthesize (7-part Output Contract)
  → AgentOutput (Pydantic) → JSON → /chat → Next.js frontend
```

### Output Contract (7-part, non-negotiable)

Every agent response follows this structure:

1. **Keywords and Themes** — 3–5 key concepts the answer addresses
2. **Concept Visualization** — diagram from Figure Generator (ConceptMap or BlockDiagram)
3. **Detailed Answer** — substantive response with headers and bullets
4. **Lecture Grounding** — citations to specific lectures with YouTube timestamp links
5. **General Knowledge Flagging** — explicit flag when drawing on material outside the course
6. **Follow-Up Questions** — 2–3 suggested next questions
7. **Go Deeper** — links to advanced papers, proofs, or implementation details

## Directory Structure

```
teaching-agent/
├── .env.example                      # QWEN_BASE_URL, QWEN_API_KEY, QDRANT_URL, etc.
├── pyproject.toml                    # uv-managed project
├── specs/                            # Project and design specs
├── src/
│   ├── frontend/                     # Next.js/React student-facing UI
│   └── agent/                        # Python backend
│       ├── main.py                   # FastAPI app — /chat endpoint
│       ├── config.py                 # Pydantic-settings; all env vars
│       │
│       ├── orchestrator/             # Google ADK orchestrator
│       │   ├── agent.py              # LlmAgent → LiteLLM → Qwen-2.5 7B Instruct
│       │   ├── prompts.py            # System prompt + output contract enforcement
│       │   └── pipeline.py           # run_query(query, history) → AgentOutput
│       │
│       ├── tools/                    # MCP tool servers (all required)
│       │   ├── base.py               # Shared base class
│       │   ├── lecture_retriever/    # MCP Server 1 — Qdrant lecture chunk retrieval
│       │   │   ├── server.py         # FastMCP server
│       │   │   └── retriever.py      # Qdrant client (stub → real)
│       │   ├── concept_linker/       # MCP Server 2 — knowledge graph traversal
│       │   │   ├── server.py
│       │   │   └── graph.py          # prerequisite / related / deeper (stub → real)
│       │   ├── paper_retriever/      # MCP Server 3 — research paper corpus
│       │   │   ├── server.py
│       │   │   └── retriever.py      # Qdrant paper store (stub → real)
│       │   ├── web_search/           # MCP Server 4 — external domain context
│       │   │   └── server.py
│       │   └── figure_generator/     # MCP Server 5 — Graphviz/TikZ diagrams
│       │       └── server.py         # returns ConceptMap / BlockDiagram JSON
│       │
│       ├── models/
│       │   └── output_contract.py    # Pydantic models mirroring frontend types.ts
│       │
│       ├── dspy/                     # DSPy integration (Pillar 2)
│       │   └── signatures.py         # QueryDecomposer — stub → DSPy optimizer
│       │
│       └── evaluation/               # Metrics harness (Pillar eval)
│           └── metrics.py            # Precision@5, Recall@20, MRR stubs
│
└── tests/
    └── agent/
        ├── test_orchestrator.py      # Mock tool scenario traces
        └── test_output_contract.py   # Output contract validation
```

## MCP Tool Servers

| Server | Purpose | Data Source |
|---|---|---|
| `lecture_retriever` | Retrieves lecture chunks by semantic similarity and metadata filters | Qdrant (`week_number`, `speaker`, `depth_level`, `youtube_link`, `start_time`…) |
| `concept_linker` | Returns concept position in knowledge graph: prerequisites, related, deeper | Knowledge graph |
| `paper_retriever` | Retrieves research papers by topic, author, or cited concept | Qdrant paper corpus |
| `web_search` | Fetches external domain context not covered in lectures | External search API |
| `figure_generator` | Generates block diagrams and concept maps on demand | Graphviz/TikZ |

### Lecture Retriever Schema

**Tool input:**

| Field | Type | Description |
|---|---|---|
| `query` | `str` | Sub-query to retrieve against |
| `depth_level` | `str \| None` | Filter: `"intro"` / `"intermediate"` / `"advanced"` |
| `week_number` | `int \| None` | Filter by course week |
| `topic` | `str \| None` | Filter by concept name |
| `top_k` | `int` | Number of results (default 5) |

**Chunk payload (Qdrant):**

| Field | Type |
|---|---|
| `chunk_id` | `str` |
| `course_name` | `str` |
| `youtube_link` | `str` |
| `week_number` | `int` |
| `video_number` | `int` |
| `date` | `str` (MMDDYY) |
| `day` | `str` |
| `video_type` | `"Main Lecture" \| "Lab" \| "Weekly Summary"` |
| `speaker` | `str` |
| `transcribed_text` | `str` |
| `start_time` | `str` |
| `end_time` | `str` |
| `section` | `str` |
| `key_concepts` | `list[str]` |
| `topics` | `list[str]` |
| `prerequisite_concepts` | `list[str]` |
| `depth_level` | `"intro" \| "intermediate" \| "advanced"` |
| `associated_equations` | `list[str]` |
| `related_topics` | `list[str]` |
| `research_papers` | `list[str]` |
| `book_names` | `list[str]` |
| `references_to_code` | `list[str]` |

## Tech Stack

| Layer | Choice |
|---|---|
| Package manager | `uv` |
| Agent framework | Google ADK (`google-adk`) |
| LLM — local dev | `ollama_chat/qwen3:latest` via Ollama (localhost:11434) |
| LLM — production | `openai/openai/gpt-oss-120b` via SV Ray cluster vLLM (10.0.10.66:8123) |
| LLM switching | Auto-detected from `QWEN_BASE_URL` in `.env` — no code change needed |
| LiteLLM | `litellm>1.83.7` |
| MCP servers | `fastmcp` |
| API server | FastAPI + uvicorn |
| Data models | Pydantic v2 |
| Vector store | Qdrant (10.0.10.58:6333) |
| Diagram generation | Graphviz |
| Frontend | Next.js / React / TypeScript |

## Getting Started

```bash
# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync

# Copy and fill in environment variables
cp .env.example .env
```

## Running the Stack

The system has three components that must be started in order. Each runs in its own terminal.

### Terminal 1 — MCP Lecture Retriever Server

**Start this first.** This is the tool server that connects to Qdrant and returns lecture chunks when the agent calls `retrieve_lectures`. The FastAPI backend cannot function without this running.

```bash
cd /path/to/teaching-agent
uv run python -m src.agent.tools.lecture_retriever.server
```

Runs on `http://localhost:8001`. Wait until you see the server ready message before starting Terminal 2.

> **Retriever mode** is controlled by `LECTURE_RETRIEVER_MODE` in `.env`:
> - `qdrant` (default) — live Qdrant vector search using Jina embeddings
> - `mock` — returns hardcoded stub data (useful for UI development without Qdrant)

### Terminal 2 — FastAPI Backend

**Start after Terminal 1.** This is the main API server. It receives queries from the frontend, runs the ReAct agent loop (Google ADK + Qwen via LiteLLM), calls the MCP tool servers, and returns a structured `AgentOutput`.

```bash
cd /path/to/teaching-agent
uv run uvicorn src.agent.main:app --host 0.0.0.0 --port 8000 --reload
```

Runs on `http://localhost:8000`. Health check: `GET /localhost:8000/health`

### Terminal 3 — Next.js Frontend

**Start after Terminal 2.** The student-facing chat UI. Sends queries to `/chat` on the FastAPI backend and renders the 7-part structured response.

```bash
cd /path/to/teaching-agent/src/frontend
npm install   # first time only
npm run dev
```

Runs on `http://localhost:3000`. Open this in your browser to use the teaching agent.

## Environment Variables

| Variable | Description |
|---|---|
| `QWEN_BASE_URL` | LLM endpoint URL. **Drives backend auto-detection**: `localhost` → Ollama, remote IP → SV Ray cluster vLLM |
| `QWEN_API_KEY` | `ollama` for local Ollama; `sv-openai-api-key` for Ray cluster |
| `QWEN_MODEL_ID` | `qwen3:latest` (local) or `openai/gpt-oss-120b` (Ray cluster) |
| `QDRANT_URL` | Qdrant host URL (production: `http://10.0.10.58:6333`) |
| `ELEVENLABS_API_KEY` | ElevenLabs TTS for the Narrate button |
| `ELEVENLABS_VOICE_ID` | Optional: cloned voice ID |
| `ELEVENLABS_MODEL_ID` | Optional: defaults to `eleven_multilingual_v2` |

### Switching between local and Ray cluster

In `.env`, only one `QWEN_*` block should be active at a time (last assignment wins):

```bash
# Local Ollama — for development
export QWEN_BASE_URL=http://localhost:11434/v1
export QWEN_API_KEY=ollama
export QWEN_MODEL_ID=qwen3:latest

# SV Ray cluster — for demo / production (comment out the block above)
export QWEN_BASE_URL=http://10.0.10.66:8123/v1
export QWEN_API_KEY=sv-openai-api-key
export QWEN_MODEL_ID=openai/gpt-oss-120b
```

`./start.sh` and `./status.sh` both read this and report the active backend automatically.

## Evaluation Targets

| Metric | Target |
|---|---|
| Precision@5 | ≥ 0.7 relevant chunks in top 5 |
| Recall@20 | ≥ 1 relevant chunk in top 20 |
| Tool-call accuracy (RLVR) | ≥ 85% |
| Lecture grounding coverage | 60–80% of answer grounded in course material |
| Citation accuracy | ≥ 95% of claims backed by citations |
| User satisfaction | ≥ 4/5 average |

## License
