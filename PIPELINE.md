# Teaching Agent Pipeline

## 1. Full System Flow

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#4A90D9', 'primaryTextColor': '#fff', 'primaryBorderColor': '#2c6fad', 'lineColor': '#6c757d', 'secondaryColor': '#f0f7ff', 'tertiaryColor': '#fff'}}}%%
flowchart TD
    classDef input     fill:#2c6fad,color:#fff,stroke:#1a4a7a
    classDef frontend  fill:#16a085,color:#fff,stroke:#0e6655
    classDef backend   fill:#4A90D9,color:#fff,stroke:#2c6fad
    classDef mcp       fill:#8e44ad,color:#fff,stroke:#6c3483
    classDef llm       fill:#f39c12,color:#fff,stroke:#d68910
    classDef db        fill:#27ae60,color:#fff,stroke:#1e8449
    classDef output    fill:#2c6fad,color:#fff,stroke:#1a4a7a
    classDef tech      fill:#e8f4f8,color:#2c3e50,stroke:#4A90D9

    A([👩‍🎓 Student Question]):::input

    subgraph FE["  🖥️  Frontend — Next.js (port 3000)  "]
        B[Chat UI\nsrc/frontend]:::frontend
        C[POST /api/agent/chat\nnext.config.ts rewrite → :8000]:::tech
    end

    subgraph BE["  ⚙️  Backend — FastAPI (port 8000)  "]
        D[main.py\n/chat endpoint]:::backend
        E[pipeline.py\nrun_query]:::backend
        F[DSPy QueryDecomposer\nstub → passthrough]:::tech
    end

    subgraph REACT["  🔄  ReAct Loop — Google ADK  "]
        G["🤖 LlmAgent\ngpt-oss-120b via LiteLLM + Ray cluster"]:::llm
        G -->|Thought| H{Which tools\nto call?}:::tech
    end

    subgraph MCP["  🔧  MCP Tool Servers — FastMCP SSE  "]
        I1["📚 lecture_retriever\n:8001/sse"]:::mcp
        I2["🕸️ concept_linker\n:8002/sse"]:::mcp
        I3["📄 paper_retriever\n:8003/sse"]:::mcp
        I4["🌐 web_search\n:8004/sse"]:::mcp
        I5["📊 figure_generator\n:8005/sse"]:::mcp
    end

    subgraph INFRA["  🗄️  Infrastructure  "]
        J1[("Qdrant :6333\nvideotranscribe_2026_05_05\nlecture chunks")]:::db
        J2["Ray cluster :8123\ngpt-oss-120b (prod)\nOllama :11434 qwen3 (local dev)"]:::llm
    end

    subgraph CONTRACT["  📋  7-Part Output Contract  "]
        K1[keywords]:::output
        K2[visualization\nConceptMap · BlockDiagram]:::output
        K3[sections\nDetailed answer]:::output
        K4[citations\nYouTube + timestamps]:::output
        K5[generalKnowledgeFlag]:::output
        K6[followUpQuestions\nexactly 3 · always present]:::output
        K7[goDeeper]:::output
    end

    A --> B --> C --> D --> E --> F --> G
    H --> I1 & I2 & I3 & I4 & I5
    I1 --> J1
    G --> J2
    I1 & I2 & I3 & I4 & I5 --> G
    G --> K1 & K2 & K3 & K4 & K5 & K6 & K7
    K1 & K2 & K3 & K4 & K5 & K6 & K7 --> L([📱 Rendered in Chat UI]):::frontend
```

---

## 2. ReAct Loop — Deep Dive

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#8e44ad', 'primaryTextColor': '#fff', 'lineColor': '#6c757d'}}}%%
sequenceDiagram
    actor Student
    participant Frontend as 🖥️ Frontend
    participant FastAPI as ⚙️ FastAPI
    participant ADK as 🔄 Google ADK
    participant Qwen as 🤖 LLM (gpt-oss-120b)
    participant Tools as 🔧 MCP Tools
    participant Qdrant as 🗄️ Qdrant

    Student->>Frontend: Ask question
    Frontend->>FastAPI: POST /chat
    FastAPI->>ADK: run_query()
    ADK->>Qwen: user message + /no_think

    loop ReAct Loop
        Qwen->>ADK: Thought: call lecture_retriever
        ADK->>Tools: retrieve_lectures(query)
        Tools->>Qdrant: vector search
        Qdrant-->>Tools: top-K chunks
        Tools-->>ADK: lecture chunks
        ADK->>Qwen: Observe: [chunks]
        Qwen->>ADK: Thought: call figure_generator
        ADK->>Tools: generate_figure(concept)
        Tools-->>ADK: ConceptMap JSON
        ADK->>Qwen: Observe: [diagram]
    end

    Qwen->>ADK: Final JSON response
    ADK->>FastAPI: AgentOutput
    FastAPI->>Frontend: ChatTurn
    Frontend->>Student: 7-part structured answer
```

---

## 3. Mind Map

```mermaid
%%{init: {'theme': 'default'}}%%
mindmap
  root((🎓 Teaching Agent))
    🖥️ Frontend
      Next.js port 3000
      Chat history panel
      Structured response renderer
        keywords chips
        visualization diagram
        sections with headers
        YouTube citations
        follow-up questions
      Demo fallback on error
    ⚙️ Backend
      FastAPI port 8000
      /chat endpoint
      pipeline.py run_query
      DSPy QueryDecomposer stub
      _parse_output 3-stage fallback
    🔄 Orchestration
      Google ADK LlmAgent
      LiteLLM bridge
      gpt-oss-120b via Ray cluster (prod)
      qwen3 via Ollama (local dev)
      /no_think flag
      ReAct loop
    🔧 MCP Tools
      lecture_retriever 8001
        Jina embeddings
        Qdrant vector search
        Filter week · depth · topic
      concept_linker 8002
        Knowledge graph
        prerequisites
        related concepts
      paper_retriever 8003
        Research paper corpus
      web_search 8004
        Tavily API
        External context
      figure_generator 8005
        ConceptMap JSON
        BlockDiagram JSON
    📋 Output Contract
      contractVersion 1.0
      keywords 3-5 concepts
      visualizations diagrams
      sections detailed answer
      citations with timestamps
      generalKnowledgeFlag
      followUpQuestions exactly 3
      goDeeper
    🗄️ Infrastructure
      Qdrant remote 10.0.10.58:6333
        videotranscribe_2026_05_05
      Ray cluster 10.0.10.66:8123
        gpt-oss-120b production
      Ollama localhost:11434
        qwen3 local dev only
    🛠️ Operations
      start.sh full stack startup
      stop.sh graceful shutdown
      status.sh health check
      logs/ per-component logs
```

---

## 4. ASCII Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                    TEACHING AGENT DATA FLOW                         │
└─────────────────────────────────────────────────────────────────────┘

  Student types question
         │
  ┌──────▼───────────────────────────────────────────────────────────┐
  │  🖥️  Next.js Frontend (port 3000)                                │
  │  POST /api/agent/chat  →  rewritten to :8000/chat                │
  └──────────────────────────────────────────────────────────────────┘
         │
  ┌──────▼───────────────────────────────────────────────────────────┐
  │  ⚙️  FastAPI Backend (port 8000)                                 │
  │  pipeline.py  →  QueryDecomposer  →  ADK Runner                  │
  └──────────────────────────────────────────────────────────────────┘
         │
  ┌──────▼───────────────────────────────────────────────────────────┐
  │  🔄  Google ADK ReAct Loop                                       │
  │                                                                  │
  │   Thought → Act → Observe → Thought → Act → ...                  │
  │                                                                  │
  │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
  │   │📚 lecture_  │  │🕸️ concept_  │  │📄 paper_    │            │
  │   │retriever    │  │linker       │  │retriever    │            │
  │   │:8001/sse    │  │:8002/sse    │  │:8003/sse    │            │
  │   └──────┬──────┘  └─────────────┘  └─────────────┘            │
  │          │         ┌─────────────┐  ┌─────────────┐            │
  │          │         │🌐 web_search│  │📊 figure_   │            │
  │          │         │:8004/sse    │  │generator    │            │
  │          │         └─────────────┘  │:8005/sse    │            │
  │          │                          └─────────────┘            │
  └──────────┼───────────────────────────────────────────────────────┘
             │
  ┌──────────▼──────────────────┐    ┌──────────────────────────────┐
  │  🗄️ Qdrant (10.0.10.58:6333) │    │  🤖 gpt-oss-120b              │
  │  videotranscribe_2026_05_05 │    │  Ray cluster :8123 (prod)    │
  │  768-dim cosine search      │    │  Ollama :11434 (local dev)   │
  └─────────────────────────────┘    └──────────────────────────────┘
                                              │
  ┌───────────────────────────────────────────▼──────────────────────┐
  │  📋 7-Part Output Contract                                       │
  │                                                                  │
  │  keywords │ visualization │ sections │ citations                 │
  │  generalKnowledgeFlag │ followUpQuestions │ goDeeper             │
  └──────────────────────────────────────────────────────────────────┘
         │
  Student sees structured answer in browser
```

---

## 5. Component Table

| Component | File | Port | Role |
|---|---|---|---|
| Frontend | `src/frontend/` | 3000 | Chat UI · renders 7-part response |
| Backend | `src/agent/main.py` | 8000 | FastAPI · orchestrates pipeline |
| Pipeline | `src/agent/orchestrator/pipeline.py` | — | ADK runner · parse JSON output |
| Agent | `src/agent/orchestrator/agent.py` | — | LlmAgent · LiteLLM → gpt-oss-120b (prod) / qwen3 (local) |
| lecture_retriever | `src/agent/tools/lecture_retriever/` | 8001 | Qdrant semantic search |
| concept_linker | `src/agent/tools/concept_linker/` | 8002 | Knowledge graph traversal |
| paper_retriever | `src/agent/tools/paper_retriever/` | 8003 | Research paper search |
| web_search | `src/agent/tools/web_search/` | 8004 | External web context |
| figure_generator | `src/agent/tools/figure_generator/` | 8005 | Diagram generation |
| Qdrant | Remote 10.0.10.58 | 6333 | Vector store · lecture chunks + papers |
| Ray cluster (vLLM) | Remote 10.0.10.66 | 8123 | Production LLM · gpt-oss-120b |
| Ollama | localhost | 11434 | Local dev LLM · qwen3:latest |

---

## 6. Design Decisions

| Decision | Choice | Why |
|---|---|---|
| LLM | gpt-oss-120b via SV Ray cluster | Production · auto-switches to Ollama/qwen3 for local dev via VLLM_BASE_URL |
| LLM bridge | LiteLLM + Google ADK | OpenAI-compatible · supports 100+ providers |
| Tool protocol | MCP over SSE | Independently deployable servers |
| Thinking mode | `/no_think` suffix | Suppresses Qwen3 chain-of-thought when using Ollama locally |
| Output parsing | 3-stage fallback | Handles JSON · markdown fences · thinking prefix |
| Vector store | Qdrant | Named vectors · filtering · cosine similarity |
| Embeddings | Jina v2 base en | 768-dim · strong semantic quality |
| Output format | 7-part JSON contract | Predictable · renderable · citable |
