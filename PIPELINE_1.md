# Teaching Agent — Architecture Guide

> **Audience:** New developers onboarding, maintainers debugging, technical reviewers.
> **Purpose:** Understand what happens at startup, during a request, where logic lives, and where to safely extend the system.

---

## 1. System Architecture

Five runtime layers. Each box is a separate OS process. Arrows show data/control flow direction.

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#4A90D9','fontSize':'14px','lineColor':'#6c757d'}}}%%
flowchart TB
    classDef browser fill:#34495e,color:#fff,stroke:#2c3e50
    classDef fe      fill:#16a085,color:#fff,stroke:#0e6655
    classDef be      fill:#2980b9,color:#fff,stroke:#1a5276
    classDef agent   fill:#8e44ad,color:#fff,stroke:#6c3483
    classDef tool    fill:#c0392b,color:#fff,stroke:#922b21
    classDef llm     fill:#e67e22,color:#fff,stroke:#ca6f1e
    classDef db      fill:#27ae60,color:#fff,stroke:#1e8449
    classDef ext     fill:#7f8c8d,color:#fff,stroke:#626567

    STUDENT([👩‍🎓 Student · browser]):::browser

    subgraph FE["🖥️  FRONTEND  ·  Next.js  ·  :3000"]
        direction LR
        UI[page.tsx\nall state lives here]:::fe
        R1[/api/agent/chat\nproxy → FastAPI :8000]:::be
        R2[/api/tts\nedge-tts narration]:::fe
    end

    subgraph BE["⚙️  BACKEND  ·  FastAPI  ·  :8000"]
        direction LR
        EP[POST /chat\nmain.py]:::be
        PL[pipeline.py\nrun_query]:::be
        VAL[Pydantic\nAgentOutput validation]:::be
        EP --> PL --> VAL
    end

    subgraph RT["🔄  AGENT RUNTIME  ·  Google ADK"]
        direction LR
        ADK[LlmAgent\nReAct loop]:::agent
        BRIDGE[LiteLLM\nprovider bridge]:::agent
        ADK --> BRIDGE
    end

    subgraph LLM_L["🤖  LLM BACKEND  (auto-selected via VLLM_BASE_URL)"]
        direction LR
        RAY["SV Ray cluster · gpt-oss-120b\n10.0.10.66:8123 — production"]:::llm
        OLLAMA["Ollama · qwen3:latest\nlocalhost:11434 — local dev"]:::llm
        ANT["Claude API\n(when model_id starts with claude-)"]:::llm
    end

    subgraph TOOLS["🔧  MCP TOOL SERVERS  ·  FastMCP SSE  ·  :8001–8005"]
        direction LR
        T1[📚 lecture\nretriever · 8001]:::tool
        T2[🕸️ concept\nlinker · 8002]:::tool
        T3[📄 paper\nretriever · 8003]:::tool
        T4[🌐 web\nsearch · 8004]:::tool
        T5[📊 figure\ngenerator · 8005]:::tool
    end

    subgraph INFRA["🗄️  INFRASTRUCTURE"]
        direction LR
        QD[("Qdrant · 10.0.10.58:6333\nlecture + paper collections")]:::db
        TAV[Tavily API\nweb results]:::ext
        CFIG[Claude Haiku API\nReact viz generation]:::ext
    end

    STUDENT --> UI
    UI --> R1
    UI --> R2
    R1 --> EP
    PL --> ADK
    BRIDGE -->|"openai/ prefix"| RAY
    BRIDGE -.->|"ollama_chat/ prefix"| OLLAMA
    BRIDGE -.->|"anthropic/ prefix"| ANT
    ADK <-->|"tool calls · HTTP/SSE"| TOOLS
    T1 --> QD
    T2 --> QD
    T3 --> QD
    T4 --> TAV
    T5 --> CFIG
    VAL -->|"ChatTurn JSON"| UI
```

### Component Callouts

| Layer | Key file | What it owns |
|---|---|---|
| **Frontend** | `src/frontend/app/page.tsx` | All React state (`turns[]`, `sessionId`, `isLoading`). Renders the two-panel layout. |
| **Proxy routes** | `src/frontend/app/api/` | `/agent/chat` rewrites to FastAPI; `/tts` calls edge-tts in-process. No auth. |
| **Structured view** | `src/frontend/components/StructuredResponseView.tsx` | Renders the 7-part agent output. TTS button, keyboard shortcuts S/V/N. |
| **Diagram renderer** | `src/frontend/components/DiagramPanel.tsx` | Dispatches: `react` → sandboxed iframe + Tailwind CDN; `concept_map` → SVG; `block_diagram` → SVG. |
| **FastAPI entry** | `src/agent/main.py` | Single `POST /chat` endpoint. LAN-only, no auth. Returns `ChatTurn`. |
| **Pipeline** | `src/agent/orchestrator/pipeline.py` | Pre-fetches Qdrant chunks, runs ADK loop, reconstructs citations, calls figure generator, validates output. |
| **Agent builder** | `src/agent/orchestrator/agent.py` | Creates `LlmAgent` with LiteLLM model + 5 MCP toolsets wired via SSE. |
| **Config / detection** | `src/agent/config.py` | `settings.is_local` / `settings.litellm_model` — single place that drives LLM selection. |
| **MCP servers** | `src/agent/tools/*/server.py` | Independent FastMCP processes. Each exposes one tool via `/sse`. |
| **Figure generator** | `src/agent/tools/figure_generator/generator.py` | 3-tier fallback: Claude Haiku → LLM JSON → hardcoded stub. |
| **Qdrant** | Remote `10.0.10.58:6333` | Two collections: `videotranscribe_2026_05_05` (8,070 lecture chunks) and `papers`. Jina 768-dim embeddings. |

---

## 2. Request Lifecycle

Trace of a single student question from browser to rendered answer.

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#8e44ad','fontSize':'13px'}}}%%
sequenceDiagram
    actor Student
    participant UI  as 🖥️ Next.js :3000
    participant API as ⚙️ FastAPI :8000
    participant PL  as pipeline.py
    participant QDL as 🗄️ Qdrant (lectures)
    participant ADK as 🔄 Google ADK
    participant LLM as 🤖 LLM (Ray / Ollama)
    participant MCP as 🔧 MCP Tools
    participant FIG as 📊 figure_generator

    Student->>UI: Type question
    UI->>API: POST /api/agent/chat {query, session_id}
    API->>PL: run_query(query, session_id)

    rect rgb(240,255,240)
        Note over PL,QDL: ① Citation pre-fetch (before agent runs)
        PL->>QDL: retrieve(query, top_k=5)
        QDL-->>PL: 5 chunks + real YouTube URLs
        Note over PL: Inject chunks as context into prompt
    end

    rect rgb(255,248,230)
        Note over PL: ② Patch json.loads for lenient tool-arg parsing
        PL->>ADK: runner.run_async(prompt + lecture context)

        loop ReAct Loop — repeats until LLM emits final JSON
            ADK->>LLM: Thought: which tools to call?
            LLM-->>ADK: tool_call(name, args)
            ADK->>MCP: SSE tool call
            MCP-->>ADK: tool result
            ADK->>LLM: Observe(result)
        end

        LLM-->>ADK: Final JSON response
        ADK-->>PL: raw text
        Note over PL: ③ Parse JSON — 3-stage fallback\n(direct → strip fences → positional scan)
    end

    rect rgb(240,248,255)
        Note over PL: ④ Reconstruct lecture citations from pre-fetched\nchunks (never from LLM output)
        PL->>FIG: make_figure(first_keyword)
        FIG-->>PL: React component or concept map JSON
        Note over PL: Validate via Pydantic AgentOutput
    end

    PL-->>API: ChatTurn
    API-->>UI: ChatTurn JSON
    UI->>Student: Renders 7-part structured answer
```

### Step-by-step notes

1. **Citation pre-fetch** — `pipeline.py` queries Qdrant for lecture chunks _before_ the agent runs. These chunks supply real YouTube URLs injected into the prompt. At the end of the pipeline, citations are reconstructed from these chunks, not from LLM output — this prevents hallucinated URLs.
2. **Lenient JSON patch** — `json.loads` is monkey-patched for the duration of the ADK call to recover from malformed tool-argument JSON emitted by `gpt-oss-120b` (e.g. `{"key": }`, `undefined`, `NaN`).
3. **ReAct loop** — ADK runs Thought→Act→Observe cycles. The LLM can call any combination of the 5 tools. The loop terminates when the LLM emits a JSON object starting with `{`.
4. **3-stage JSON parse** — Handles: ① clean JSON, ② markdown-fenced JSON (```json...```), ③ positional scan for first `{` in mixed text.
5. **Figure generation** — Always runs after the agent. Uses the first keyword from the LLM's output as the concept.

---

## 3. MCP Tool Map

Each MCP server is an independent process. The agent calls them via HTTP/SSE.

```mermaid
%%{init: {'theme':'base','themeVariables':{'fontSize':'13px'}}}%%
flowchart LR
    classDef tool fill:#c0392b,color:#fff,stroke:#922b21
    classDef db   fill:#27ae60,color:#fff,stroke:#1e8449
    classDef ext  fill:#7f8c8d,color:#fff,stroke:#626567

    subgraph TOOLS["MCP Tool Servers"]
        T1["📚 lecture_retriever\n:8001\nsemantic search over lecture chunks"]:::tool
        T2["🕸️ concept_linker\n:8002\nprerequisites + related concepts"]:::tool
        T3["📄 paper_retriever\n:8003\nresearch paper corpus search"]:::tool
        T4["🌐 web_search\n:8004\nTavily external web search"]:::tool
        T5["📊 figure_generator\n:8005\ngenerates visualization JSON"]:::tool
    end

    QD_L[("Qdrant\nvideotranscribe_2026_05_05\n8,070 chunks · Jina 768-dim")]:::db
    QD_P[("Qdrant\npapers\npaper corpus · Jina 768-dim")]:::db
    TAV[Tavily API\nWEB_SEARCH_API_KEY]:::ext
    CH["Claude Haiku API\n.env.personal → ANTHROPIC_API_KEY\n(gitignored — per-developer)"]:::ext
    FALLBACK["Ollama / Ray cluster\nJSON fallback if no Claude key"]:::ext

    T1 --> QD_L
    T2 --> QD_L
    T3 --> QD_P
    T4 --> TAV
    T5 -->|"① try Claude first"| CH
    T5 -->|"② fallback"| FALLBACK
```

> **Note:** `figure_generator` is also called directly by `pipeline.py` after every query (not only via the agent's tool call). The MCP server exposes it optionally to the agent; the pipeline calls it unconditionally to guarantee every response has a visualization.

---

## 4. Visualization Generation Strategy

```mermaid
%%{init: {'theme':'base','themeVariables':{'fontSize':'13px'}}}%%
flowchart TD
    classDef decision fill:#8e44ad,color:#fff,stroke:#6c3483
    classDef good     fill:#27ae60,color:#fff,stroke:#1e8449
    classDef warn     fill:#e67e22,color:#fff,stroke:#ca6f1e
    classDef bad      fill:#7f8c8d,color:#fff,stroke:#626567

    A([make_figure\nconcept, diagram_type])
    B{"ANTHROPIC_API_KEY\nset in .env.personal?"}:::decision
    C["Call Claude Haiku\nclaude-haiku-4-5\ntemp=0 for determinism"]:::good
    D{"API call\nsucceeded?"}:::decision
    E["kind: react\nFull React component\n+ Tailwind CSS\n→ sandboxed iframe"]:::good
    F{"is_local?\nlocalhost in VLLM_BASE_URL"}:::decision
    G["Ollama /api/generate\n+ think:false"]:::warn
    H["Ray cluster\n/chat/completions"]:::warn
    I{"Valid JSON\nwith kind field?"}:::decision
    J["kind: concept_map\nor block_diagram\n→ SVG renderer"]:::warn
    K["Hardcoded stub\nplaceholder diagram"]:::bad

    A --> B
    B -->|Yes| C --> D
    D -->|Yes| E
    D -->|No| F
    B -->|No| F
    F -->|Yes| G --> I
    F -->|No| H --> I
    I -->|Yes| J
    I -->|No| K
```

**Claude key lives in `.env.personal`** (gitignored). Each developer obtains their own key. Without it, the system silently falls back to LLM-generated JSON diagrams. The frontend renders all three kinds transparently.

---

## 5. Startup Topology

`start.sh` orchestrates a fixed startup order. All processes run in the background; logs go to `logs/`.

```mermaid
%%{init: {'theme':'base','themeVariables':{'fontSize':'13px'}}}%%
flowchart TD
    classDef check fill:#2980b9,color:#fff,stroke:#1a5276
    classDef proc  fill:#27ae60,color:#fff,stroke:#1e8449
    classDef wait  fill:#e67e22,color:#fff,stroke:#ca6f1e
    classDef done  fill:#8e44ad,color:#fff,stroke:#6c3483

    S([./start.sh])
    A["① Health checks\nQdrant · Ray cluster\ncurl --max-time 5\n(non-blocking — continues on fail)"]:::check
    B["② Start 5 MCP servers\n:8001 :8002 :8003 :8004 :8005\n(background)"]:::proc
    C["③ sleep 4s\nwait for MCP readiness"]:::wait
    D["④ Start FastAPI backend\n:8000 (background)"]:::proc
    E["⑤ sleep 2s"]:::wait
    F["⑥ rm -rf .next\nnpm run dev\n:3000 (background)"]:::proc
    G([Stack ready\nhttp://localhost:3000]):::done

    S --> A --> B --> C --> D --> E --> F --> G
```

**To stop:** `./stop.sh` — kills all processes except Qdrant and Ollama (those are external/persistent).
**Logs:** `tail -f logs/backend.log`, `logs/mcp_*.log`, `logs/frontend.log`.

---

## 6. LLM Backend Auto-Selection

Provider is selected once at agent startup, driven entirely by `VLLM_BASE_URL` in `.env`.

```mermaid
%%{init: {'theme':'base'}}%%
flowchart LR
    classDef cond fill:#8e44ad,color:#fff,stroke:#6c3483
    classDef res  fill:#27ae60,color:#fff,stroke:#1e8449

    ENV[VLLM_BASE_URL\nin .env]
    A{localhost or\n127.0.0.1?}:::cond
    B{model_id starts\nwith claude-?}:::cond
    C["LiteLLM prefix: ollama_chat/\nAPI base: stripped /v1\nextra_body: {think: false}"]:::res
    D["LiteLLM prefix: anthropic/\nAPI key: .env.personal"]:::res
    E["LiteLLM prefix: openai/\nAPI base: vllm_base_url as-is\n→ Ray cluster vLLM"]:::res

    ENV --> A
    A -->|Yes| C
    A -->|No| B
    B -->|Yes| D
    B -->|No| E
```

**No code changes needed to switch providers** — only `.env` changes. The `ollama_chat/` prefix is required for Ollama because the OpenAI-compat endpoint embeds Qwen3 chain-of-thought in response content, making output unparseable.

---

## 7. Output Contract

Every response must conform to `AgentOutput` (`src/agent/models/output_contract.py`). The frontend renders it in `StructuredResponseView.tsx`.

| Field | Type | Rendered where |
|---|---|---|
| `contractVersion` | `"1.0"` | Not displayed |
| `keywords` | `string[]` | Keyword chips |
| `summary` | `string \| null` | Summary box |
| `sections` | `Section[]` | Main answer panels (jump with **S**) |
| `visualizations` | `Visualization[]` | Right panel — diagram (jump with **V**) |
| `citations` | `Citation[]` | Left sidebar Sources list |
| `generalKnowledgeFlag` | `string \| null` | Warning banner when LLM draws outside course material |
| `followUpQuestions` | `string[]` | Follow-up chips (exactly 3, always present) |
| `goDeeper` | `GoDeeper[]` | Advanced reading links |

**Citation kinds:** `lecture` · `paper` · `web` · `general_knowledge`.

**Citation integrity rule:** Lecture citations are built from Qdrant-retrieved chunks in `pipeline.py`, never from LLM output. This guarantees accurate YouTube URLs with real timestamps.

---

## 8. Session Management

- Sessions are stored in `InMemorySessionService` (Google ADK) — they are **not persisted to disk**.
- `session_id` is a UUID generated client-side in `page.tsx` and sent with every request.
- The same session allows multi-turn context: the agent sees prior turns within its conversation window.
- Restarting the backend clears all sessions. The frontend generates a new `sessionId` on page load.

---

## 9. Component Reference

| Component | File | Port | Notes |
|---|---|---|---|
| Next.js frontend | `src/frontend/` | 3000 | All UI state, proxy routes, TTS |
| FastAPI backend | `src/agent/main.py` | 8000 | Entry point, CORS, single endpoint |
| Pipeline | `src/agent/orchestrator/pipeline.py` | — | Core orchestration logic |
| Agent builder | `src/agent/orchestrator/agent.py` | — | LiteLLM + MCP wiring |
| Config | `src/agent/config.py` | — | LLM auto-detection, all settings |
| lecture_retriever | `src/agent/tools/lecture_retriever/` | 8001 | Jina embeddings → Qdrant |
| concept_linker | `src/agent/tools/concept_linker/` | 8002 | Knowledge graph traversal |
| paper_retriever | `src/agent/tools/paper_retriever/` | 8003 | Research paper search |
| web_search | `src/agent/tools/web_search/` | 8004 | Tavily API |
| figure_generator | `src/agent/tools/figure_generator/` | 8005 | Claude Haiku → React viz |
| Qdrant | Remote `10.0.10.58` | 6333 | `videotranscribe_2026_05_05` + `papers` |
| Ray cluster (vLLM) | Remote `10.0.10.66` | 8123 | `gpt-oss-120b` — production LLM |
| Ollama | `localhost` | 11434 | `qwen3:latest` — local dev only |

---

## 10. Design Decisions

| Decision | Choice | Why |
|---|---|---|
| Citation source | Qdrant chunks, not LLM | Eliminates hallucinated YouTube URLs entirely |
| LLM selection | Auto-detect from `VLLM_BASE_URL` | Zero-code switch between Ollama and Ray cluster |
| `ollama_chat/` prefix | Native Ollama API, not OpenAI-compat | OpenAI-compat embeds Qwen3 chain-of-thought in content, breaking JSON parse |
| Tool protocol | MCP over SSE | Each tool is independently deployable and restartable |
| JSON parse | 3-stage fallback | LLMs sometimes emit markdown fences or prepend reasoning text |
| Lenient `json.loads` patch | Monkey-patch during ADK call | `gpt-oss-120b` emits `{"key": }` (valid JS, invalid JSON); patching avoids ADK crash |
| Figure generation | Claude Haiku → LLM JSON → stub | Rich React UI when available; graceful degradation always |
| Embedding model | Jina v2 base en (768-dim) | Strong semantic quality; loaded with `AutoModel` (not `SentenceTransformer`, which crashes with transformers 5.x) |
| `transformers` pinned `<5.0` | `pyproject.toml` constraint | `SentenceTransformer` incompatibility; do not bump |
| TTS | edge-tts (Microsoft neural) | No API key required; sufficient voice quality |
| Follow-up questions | Exactly 3, always | Ensures `FollowUpChips` panel always has content |
