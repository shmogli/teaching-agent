# Teaching Agent — Runtime Flow & Debugging Guide

## System Architecture Overview

This is a **multi-service AI teaching assistant** with the following components:

```
┌─────────────────────────────────────────────────────────────────┐
│                      USER BROWSER                                │
│                   (localhost:3000)                                │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP POST /chat
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│           FASTAPI BACKEND (port 8000)                             │
│  - main.py: /chat endpoint entry point                           │
│  - pipeline.py: orchestrates full ReAct loop                    │
│  - agent.py: builds Google ADK agent with MCP tools             │
└──────────────────────────┬──────────────────────────────────────┘
                           │ Dispatches to MCP tools
                           ▼
        ┌──────────────────┴──────────────────┐
        │                                     │
        ▼                                     ▼
┌──────────────────────┐            ┌──────────────────────┐
│  MCP Servers         │            │  External Services   │
│  (5 total)           │            │                      │
│                      │            │  • Qdrant (vector    │
│ • lecture_retriever  ├────────────┤    DB)               │
│   (port 8001)        │            │  • LLM Backend       │
│                      │            │    (Ray cluster)     │
│ • concept_linker     │            │  • Ollama (local)    │
│   (port 8002)        │            │  • Web APIs          │
│                      │            │                      │
│ • paper_retriever    │            │                      │
│   (port 8003)        │            │                      │
│                      │            │                      │
│ • web_search         │            │                      │
│   (port 8004)        │            │                      │
│                      │            │                      │
│ • figure_generator   │            │                      │
│   (port 8005)        │            │                      │
└──────────────────────┘            └──────────────────────┘
```

---

## Request Lifecycle: "What is RAG?" → Full Response

### Phase 1: HTTP Request Entry → Backend Load

**File: `src/agent/main.py:30-39`**

```
POST /chat {"query": "What is RAG?", "session_id": "abc123"}
    ↓
FastAPI validates ChatRequest Pydantic model
    ↓
Calls: run_query(query="What is RAG?", session_id="abc123")
```

**🔴 Breakpoint 1:** `src/agent/main.py:31` — Set breakpoint at `async def chat()` to inspect incoming request.

---

### Phase 2: Query Preprocessing & Lecture Retrieval

**File: `src/agent/orchestrator/pipeline.py:41-80`**

```
run_query()
    ↓
_get_runner() — creates/reuses Google ADK Runner with agent
    ↓
_run_query_inner()
    ├─ Create session for memory (InMemorySessionService)
    │
    ├─ DSPy Query Decomposition (line 74)
    │  └─ QueryDecomposer.decompose("What is RAG?")
    │     Converts: "What is RAG?" → ["What is RAG?", "How does RAG work?", ...]
    │     (Currently a stub — passthrough until Pillar 2)
    │
    └─ Pre-retrieve lecture chunks (line 78)
       └─ retrieve() — Qdrant vector search
          ├─ Embed query: "What is RAG?" → 768-dim vector (Jina)
          └─ Qdrant search: find top-5 similar chunks
             └─ Returns: List[ChunkInfo with youtube_link, start_time, etc.]
```

**🔴 Breakpoint 2:** `src/agent/orchestrator/pipeline.py:74` — Step into `QueryDecomposer.decompose()` to see query decomposition.

**🔴 Breakpoint 3:** `src/agent/tools/lecture_retriever/qdrant_retriever.py` — Function `retrieve()`. Watch:
- How the query gets embedded
- The actual Qdrant search call
- What chunks are retrieved
- Similarity scores

**Key Variable:** `lecture_context` (lines 78-80) — this is the grounded context the LLM will see.

---

### Phase 3: Agent Reasoning Loop (ReAct)

**File: `src/agent/orchestrator/agent.py`**

```
runner.run(
    messages=[...],
    config=...
)
    ↓
Google ADK ReAct loop begins:
    ├─ [THINKING]
    │  • LLM receives enriched_query + lecture_context
    │  • Decides: which MCP tools to call?
    │  • Options: lecture_retriever, concept_linker, paper_retriever, web_search, figure_generator
    │
    ├─ [TOOL_USE]
    │  • Dispatches to selected MCP servers (e.g., figure_generator for diagram)
    │  • Waits for tool results
    │  • Agent repeats [THINKING] with tool results
    │
    └─ [FINAL_RESPONSE]
       • LLM outputs structured response matching AgentOutput contract
```

**🔴 Breakpoint 4:** `src/agent/orchestrator/agent.py` — Look for the `build_agent()` function or wherever `runner.run()` is called. Watch the loop iterations.

---

### Phase 4: Response Formatting & Return

**File: `src/agent/orchestrator/pipeline.py:80-150 (estimated)`**

```
Agent loop completes
    ↓
Parse agent_result into ChatTurn
    ├─ Extract: AgentOutput (7-part contract)
    ├─ Build citations: LECTURE, PAPER, WEB, GENERAL_KNOWLEDGE
    └─ Attach visualization (React component JSX)
    ↓
Return ChatTurn to FastAPI
    ↓
FastAPI serializes as JSON
    ↓
Frontend receives + renders response
```

**🔴 Breakpoint 5:** After agent loop — inspect the final `ChatTurn` object before return.

---

## Service Startup Sequence (for Multi-Service Debugging)

**When you run `debug_scripts/start_all_debug.py`:**

1. **FastAPI Backend** (port 8000) starts first
   - Loads `.env` variables
   - Initializes CORS middleware
   - Defines `/chat` and `/tts` endpoints
   - Waits for requests

2. **MCP Servers** start in parallel (ports 8001-8005)
   - Each creates its own MCP server using `fastmcp`
   - Each connects to shared external services (Qdrant, LLM)
   - Each waits for SSE client connections

3. **Flow when a request hits:**
   ```
   POST /chat → FastAPI backend receives
               → backend creates ADK Runner with MCP client stubs
               → backend calls agent.run()
               → agent dispatches to MCP tool servers
               → MCP servers return results
               → agent synthesizes response
               → response returns to frontend
   ```

---

## Key Files & Their Roles

| File | Purpose | Key Functions |
|------|---------|----------------|
| `src/agent/main.py` | FastAPI entry point | `chat()`, `text_to_speech()`, `health()` |
| `src/agent/orchestrator/pipeline.py` | Request orchestration | `run_query()`, `_run_query_inner()`, lecture retrieval |
| `src/agent/orchestrator/agent.py` | Agent builder | `build_agent()` — creates ADK agent with MCP tools |
| `src/agent/tools/lecture_retriever/qdrant_retriever.py` | Qdrant search | `retrieve()` — embeds query, searches, returns chunks |
| `src/agent/tools/lecture_retriever/server.py` | MCP server wrapper | `retrieve_lectures()` tool definition |
| `src/agent/config.py` | Settings & env vars | Determines Ollama vs Ray cluster, port configs |
| `src/agent/models/output_contract.py` | Response schema | `AgentOutput`, `ChatTurn`, `Citation`, `Visualization` |

---

## Important Modules & Data Flows

### Embedding Pipeline (Query → Vector)
```
Query: "What is RAG?"
    ↓
AutoModel.encode() (Jina v2)
    ↓
768-dimensional float array
    ↓
Qdrant vector search
    ↓
Top-5 similar chunk IDs + scores
```

**File:** `src/agent/tools/lecture_retriever/qdrant_retriever.py` — look for embedding call.

### Qdrant Payload Structure
Each chunk in Qdrant carries:
```json
{
  "topic": "RAG Fundamentals",
  "key_concept_names": ["retrieval", "generation", "augmentation"],
  "prerequisites": ["embeddings", "vector databases"],
  "related_topics": ["semantic search", "LLMs"],
  "depth_level": "intermediate",
  "lecture_text": "...",
  "speaker": "Dr. Smith",
  "youtube_link": "https://youtube.com/...",
  "start_time": 1200,
  "week_number": 3,
  ...
}
```

**File:** `src/agent/models/chunk.py` or similar — look for the Chunk/ChunkInfo model.

### LLM Backend (Dual Mode)
```
Config: VLLM_BASE_URL environment variable
    ↓
If "localhost" → Ollama (local, qwen3:latest)
If remote IP → Ray cluster vLLM (gpt-oss-120b)
    ↓
LiteLLM translates provider + model to OpenAI-compatible API
    ↓
Agent uses provider-agnostic message format
```

**File:** `src/agent/config.py` — look for `is_local` logic.

---

## Debugging Strategies

### Strategy 1: Debug a Single Query (No Server)

**Best for:** Understanding the pipeline flow end-to-end.

1. **Launch:** `🧠 Debug Single Query (No Server)`
2. **Set breakpoints:**
   - `src/agent/orchestrator/pipeline.py:41` — `async def run_query()`
   - `src/agent/tools/lecture_retriever/qdrant_retriever.py:N` — `def retrieve()`
3. **Step through** with F10 (step over) and F11 (step into)
4. **Watch variables:** `decomposed`, `lecture_context`, `agent_result`

---

### Strategy 2: Debug Backend + MCP Server Pair

**Best for:** Debugging tool integration without full system.

1. **Launch compound:** `🔄 Backend + Lecture Retriever`
2. **Backend breakpoint:** `src/agent/main.py:31` — `async def chat()`
3. **MCP breakpoint:** `src/agent/tools/lecture_retriever/qdrant_retriever.py` — `def retrieve()`
4. **Send request via curl:**
   ```bash
   curl -X POST http://localhost:8000/chat \
     -H "Content-Type: application/json" \
     -d '{"query": "What is RAG?", "session_id": "debug"}'
   ```
5. **Trace execution** across services in VS Code.

---

### Strategy 3: Full Stack Debugging

**Best for:** End-to-end system testing with breakpoints everywhere.

1. **Launch:** `🚀 Full Stack (Backend + MCP Servers)`
2. **Set breakpoints** in any file across all services
3. **Use frontend** or curl to send requests
4. **All breakpoints trigger** in VS Code debugger
5. **Inspect variables** across service boundaries

---

## VS Code Debugger Essentials

### Setting Breakpoints
- **Click** on line number in editor → red dot appears
- **Conditional:** Right-click breakpoint → add condition (e.g., `len(results) == 0`)
- **Logpoint:** Right-click → add logpoint (prints without stopping)

### Stepping
- **F10** — Step over (execute next line, don't dive into function)
- **F11** — Step into (dive into function call)
- **Shift+F11** — Step out (finish current function, return to caller)
- **F5** — Continue (resume execution until next breakpoint)

### Inspecting State
- **Variables panel** (left sidebar) — shows local and global scope
- **Watch expressions** — right-click variable → "Add to Watch"
- **Debug console** (bottom) — type Python expressions to evaluate
- **Call stack** (left sidebar) — shows function call chain

### Common Inspection Tasks

**Inspect retrieved chunks:**
```python
# In debug console while paused at retrieval:
results  # List[RetrievedChunk]
results[0].chunk.topic
results[0].chunk.youtube_link
results[0].similarity_score
```

**Inspect agent state:**
```python
# While paused in agent reasoning loop:
messages  # List of messages sent to LLM
tool_calls  # Pending tool use requests
final_response  # Structured output
```

---

## Troubleshooting Common Issues

### "ModuleNotFoundError: No module named 'src.agent'"
- **Cause:** PYTHONPATH not set or .venv not activated
- **Fix:** Launch configurations already set `PYTHONPATH="${workspaceFolder}/src"` — ensure you're using launch.json configs, not running directly

### "ConnectionRefusedError: [Errno 111] Connection refused (Qdrant)"
- **Cause:** Qdrant not running or on wrong IP
- **Fix:** 
  1. Check `.env` — is `QDRANT_URL` correct? (should be `http://10.0.10.58:6333`)
  2. Run task: `✅ Check Qdrant Health`
  3. Verify network connectivity to 10.0.10.58

### "TimeoutError: connection timeout" (LLM calls slow)
- **Cause:** Ray cluster at 10.0.10.66 slow or unreachable
- **Fix:**
  1. Switch to local Ollama in `.env` (comment out Ray, uncomment Ollama)
  2. Run task: `✅ Check LLM Backend Health`
  3. Verify Ollama is running: `curl http://localhost:11434/api/tags`

### "No results from Qdrant"
- **Cause:** Wrong collection name, no embeddings, or empty query
- **Fix:**
  1. Check `.env`: `QDRANT_LECTURE_COLLECTION=videotranscribe_2026_05_05`
  2. Breakpoint at retrieval → inspect `results` list
  3. Try a simpler query: "RAG" instead of complex question

---

## Example Debugging Session: "What is RAG?"

### Step 1: Launch Backend
1. Open VS Code command palette: `Cmd+Shift+D`
2. Select `🎯 FastAPI Backend (Port 8000)`
3. Click green play button
4. Wait for "Uvicorn running on http://0.0.0.0:8000"

### Step 2: Set Initial Breakpoints
1. Open `src/agent/main.py`
2. Click line 31 (async def chat) → red breakpoint
3. Open `src/agent/orchestrator/pipeline.py`
4. Click line 74 (QueryDecomposer.decompose) → red breakpoint
5. Open `src/agent/tools/lecture_retriever/qdrant_retriever.py`
6. Click inside `retrieve()` function → red breakpoint

### Step 3: Trigger Request
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "What is RAG?", "session_id": "demo"}'
```

### Step 4: Debug Flow
1. **Stops at line 31** (chat endpoint)
   - Inspect: `request.query` = "What is RAG?"
   - Press F5 to continue
2. **Stops at line 74** (query decomposition)
   - Inspect: `query` parameter
   - Press F11 to step into QueryDecomposer
3. **Stops at retrieval** (qdrant_retriever.py)
   - Inspect: `query` being embedded
   - Step through embedding call
   - Watch: `results` after Qdrant search
4. **Inspect final response** (add breakpoint before return in pipeline.py)
   - See the structured ChatTurn object
   - Check citations, visualization, reasoning steps

---

## Next Steps

After understanding the flow:
1. **Modify queries** in `debug_scripts/debug_query.py` to test edge cases
2. **Add breakpoints** in LLM agent loop (`src/agent/orchestrator/agent.py`) to see ReAct reasoning
3. **Debug MCP servers** individually (e.g., figure_generator) to understand diagram generation
4. **Profile performance** — use VS Code timing to find slow queries
5. **Inspect Qdrant** directly via its web UI or API to verify chunk quality

---

## Additional Resources

- **Google ADK Docs:** https://ai.google.dev/adk (agent builder, tool use, sessions)
- **FastAPI Docs:** https://fastapi.tiangolo.com/ (async routes, middleware)
- **Qdrant Docs:** https://qdrant.tech/documentation/ (vector search, filtering)
- **LiteLLM Docs:** https://docs.litellm.ai/ (multi-provider LLM abstraction)
- **VS Code Python Debugging:** https://code.visualstudio.com/docs/python/debugging

