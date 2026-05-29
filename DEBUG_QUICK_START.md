# Debug Quick Start — Teaching Agent

**TL;DR:** Open VS Code, press `Cmd+Shift+D`, select a launch config, press `F5`. Step with `F10`/`F11`. Inspect variables in left panel.

---

## 🚀 Fastest Path to Understanding the Code

### Option A: Single Query (5 minutes, no server)
```bash
1. Press Cmd+Shift+D
2. Select: "🧠 Debug Single Query (No Server)"
3. Press F5
4. Set breakpoint in src/agent/orchestrator/pipeline.py line 41
5. Watch variables as code executes
```

### Option B: Full Backend + Requests (10 minutes)
```bash
1. Press Cmd+Shift+D
2. Select: "🎯 FastAPI Backend (Port 8000)"
3. Press F5 → backend starts
4. Set breakpoint in src/agent/main.py line 31
5. In terminal, run:
   curl -X POST http://localhost:8000/chat \
     -H "Content-Type: application/json" \
     -d '{"query": "What is RAG?", "session_id": "test"}'
6. Breakpoint triggers → inspect request
7. Press F5 to continue → trace through full pipeline
```

### Option C: Full Stack (all services)
```bash
1. Press Cmd+Shift+D
2. Select: "🚀 Full Stack (Backend + MCP Servers)"
3. Press F5 → all 6 services start
4. Set breakpoints in any file
5. Send request via curl (see Option B)
6. Watch breakpoints fire across services
```

---

## 🎯 Keyboard Shortcuts for Debugging

| Shortcut | Action | Use Case |
|----------|--------|----------|
| `F5` | Continue | Resume after breakpoint |
| `F10` | Step Over | Execute next line, skip function internals |
| `F11` | Step Into | Dive into function to see internal logic |
| `Shift+F11` | Step Out | Exit current function, back to caller |
| `Cmd+K Cmd+C` | Run to Cursor | Jump to specific line without breakpoint |
| `Cmd+Shift+D` | Open Run & Debug | Show debugging panel |
| `Cmd+Shift+Y` | Debug Console | Evaluate Python expressions |
| `Cmd+B` | Toggle Breakpoint | Click line number (easier) |

---

## 🔴 Where to Set Breakpoints (by Goal)

### Goal: Understand Request Flow
```
src/agent/main.py:31
    ↓ (press F5 to continue)
src/agent/orchestrator/pipeline.py:41
    ↓
src/agent/orchestrator/pipeline.py:74 (query decomposition)
    ↓
src/agent/tools/lecture_retriever/qdrant_retriever.py:N (retrieval)
```

### Goal: Debug Qdrant Search
```
src/agent/tools/lecture_retriever/qdrant_retriever.py:N
    • Inspect: query, embeddings, search results
    • Watch: similarity_scores
    • Check: chunk metadata (topic, youtube_link, etc.)
```

### Goal: Debug Agent Reasoning
```
src/agent/orchestrator/agent.py (in build_agent() or after runner.run())
    • Inspect: agent_input, messages
    • Watch: tool_calls, tool_results
    • See: reasoning chain-of-thought
```

### Goal: Debug LLM Configuration (Ollama vs Ray)
```
src/agent/config.py
    • Inspect: is_local, VLLM_BASE_URL
    • See: which LLM provider is selected
    • Verify: API keys loaded from .env
```

### Goal: Debug MCP Tool (e.g., figure_generator)
```
src/agent/tools/figure_generator/server.py:N
    • Set breakpoint at tool function definition
    • Send request that triggers that tool
    • Inspect: input args, tool_result
```

---

## 📍 Common Breakpoint Locations

```
┌─ User sends query via frontend
│
└─ src/agent/main.py:31 (POST /chat endpoint)
   │
   ├─ Set breakpoint here to inspect incoming request
   │
   └─ src/agent/orchestrator/pipeline.py:41 (run_query)
      │
      ├─ Set breakpoint here to see query preprocessing
      │
      ├─ src/agent/orchestrator/pipeline.py:74 (QueryDecomposer)
      │  └─ See how query is decomposed into sub-questions
      │
      └─ src/agent/tools/lecture_retriever/qdrant_retriever.py (retrieve)
         │
         ├─ Set breakpoint here to debug embedding
         ├─ Watch: embedding vectors
         └─ Watch: Qdrant search results + scores
      
      └─ src/agent/orchestrator/agent.py (runner.run)
         │
         ├─ Set breakpoint here to debug ReAct loop
         ├─ Watch: LLM messages
         ├─ Watch: tool_use decisions
         └─ Watch: tool results coming back

└─ Response serialized as ChatTurn JSON back to frontend
```

---

## 🔍 How to Inspect Variables

### Method 1: Hover Over Variable
```python
results = retrieve(query)  # Hover over 'results' → see type and contents
```

### Method 2: Variables Panel
1. Left sidebar → **Run and Debug** panel (Cmd+Shift+D)
2. Look at **Variables** section
3. Expand nested objects by clicking ▶️

### Method 3: Debug Console
1. Open debug console: `Cmd+Shift+Y`
2. Type Python expressions:
   ```python
   len(results)  # → 5
   results[0]  # → whole object
   results[0].chunk.topic  # → "RAG Fundamentals"
   results[0].similarity_score  # → 0.85
   ```

### Method 4: Watch Expression
1. Right-click variable → **Add to Watch**
2. Variable appears in **Watch** section
3. Updates as you step through code

---

## 🎬 Step-by-Step Debugging: "What is RAG?"

### Start
1. **Launch:** `🎯 FastAPI Backend (Port 8000)` (F5)
2. **Breakpoint:** Click line 31 in `src/agent/main.py` (red dot)

### Request Arrives
3. In terminal:
   ```bash
   curl -X POST http://localhost:8000/chat \
     -H "Content-Type: application/json" \
     -d '{"query": "What is RAG?", "session_id": "debug"}'
   ```
4. **Breakpoint hits** → You're now in the debugger
5. **Inspect:** `request.query` in Variables panel → "What is RAG?"
6. **Continue:** Press F5

### Query Processing
7. **New breakpoint hits** at `src/agent/orchestrator/pipeline.py:41`
8. **Inspect:** Function parameters, local variables
9. **Step Into:** Press F11 to dive into query decomposition
10. **Watch:** How query is transformed

### Qdrant Search
11. **New breakpoint hits** at lecture retriever
12. **Step Into:** Embedding call (F11)
13. **Inspect:** How "What is RAG?" becomes a vector
14. **Step Over:** Qdrant search call (F10)
15. **Inspect:** `results` list
    - Hover or use debug console: `len(results)`, `results[0].similarity_score`

### Agent Reasoning
16. **Step Out** to main pipeline (Shift+F11)
17. **Step Into** agent.run() call (F11)
18. **Watch:** LLM messages, tool calls
19. **Inspect:** How agent decides which tools to use

### Response
20. **Step to end** of pipeline
21. **Inspect:** Final `ChatTurn` object
22. **See:** citations, visualization, reasoning steps

---

## 🛠️ Debugging Common Scenarios

### "Why are Qdrant results wrong?"
```
1. Launch: "🧠 Debug Single Query (No Server)"
2. Breakpoint at: src/agent/tools/lecture_retriever/qdrant_retriever.py
3. Modify debug_scripts/debug_query.py query
4. Step through embedding + search
5. Inspect: results[i].chunk.topic, .similarity_score
6. Check: Is embedding correct? Are scores high enough?
```

### "Why is the agent choosing wrong tools?"
```
1. Launch: "🎯 FastAPI Backend"
2. Breakpoint at: src/agent/orchestrator/agent.py (tool_use decision)
3. Inspect: agent_input, context_messages
4. Check: Is the lecture context being passed?
5. Inspect: What tool is agent selecting?
6. Reason: Does the tool choice make sense for the query?
```

### "Why is LLM response slow?"
```
1. Launch: "🎯 FastAPI Backend"
2. Open debug console: Cmd+Shift+Y
3. Check which LLM is configured:
   from src.agent.config import settings
   print(settings.is_local, settings.vllm_base_url)
4. If ray cluster: is it reachable? (run task: ✅ Check LLM Backend Health)
5. Consider switching to local Ollama in .env for faster iteration
```

### "Why are MCP servers not connecting?"
```
1. Launch: "🚀 Full Stack (Backend + MCP Servers)"
2. Watch terminal for startup errors
3. Debug console: try calling tools manually
4. Check ports: lsof -i :8001 (lecture_retriever)
5. Run tasks: ✅ Check Qdrant Health, ✅ Check LLM Backend Health
```

---

## 📊 Variable Inspector Cheat Sheet

### When paused at lecture retrieval:
```python
# Check input
query  # "What is RAG?"

# Check embedding
embeddings  # np.array of shape (768,)
embeddings.shape  # (768,)
embeddings.mean()  # ~0.1 (typical for embeddings)

# Check results
results  # List[RetrievedChunk]
len(results)  # Should be 5 (top_k=5)
results[0]  # Inspect first result

# Inspect a single result
r = results[0]
r.similarity_score  # 0.85 (higher = more similar)
r.chunk.topic  # "RAG Fundamentals"
r.chunk.youtube_link  # "https://youtube.com/..."
r.chunk.start_time  # 1200 (seconds into video)
```

### When paused at agent loop:
```python
# Check agent state
messages  # List of all conversation messages
len(messages)  # Number of turns
messages[-1]  # Last message

# Check tool calls
tool_calls  # List of tools the agent wants to invoke
tool_calls[0].function.name  # "figure_generator"
tool_calls[0].function.arguments  # {"concept": "RAG"}

# Check tool results
tool_results  # What did the tool return?
tool_results[0]  # First result
```

### When paused at response formatting:
```python
# Check final output
agent_result  # Raw response from agent
final_output  # Parsed AgentOutput
final_output.reasoning  # Chain-of-thought
final_output.answer  # Main answer text
final_output.citations  # List of citations
final_output.visualization  # React JSX code for diagram
```

---

## 🆘 If You're Stuck

1. **Can't set breakpoint?**
   - Make sure you're using a launch config (F5), not running code directly
   - Check Python interpreter: Settings → Python → Default Interpreter Path
   - Should point to `.venv/bin/python`

2. **Breakpoint never hits?**
   - Make sure your request actually reaches that code path
   - Check: Is the service running? (Look for "Uvicorn running..." in terminal)
   - Send request again after setting breakpoint
   - Use print statements as fallback: `print(f"DEBUG: {var}")` then check console

3. **Variables show "Cannot read property"?**
   - Object might be in a different scope
   - Try debug console: type expression directly
   - Hover over simpler variables first (strings, numbers)

4. **Debug console doesn't work?**
   - Make sure you're actually paused (not running)
   - Focus on debug console (bottom panel)
   - Type: `len(results)` and press Enter

---

## 📚 Related Files

- **Launch configs:** `.vscode/launch.json` — all debug configurations
- **Helper tasks:** `.vscode/tasks.json` — health checks, config summary
- **Debug scripts:** `debug_scripts/debug_query.py`, `start_all_debug.py`
- **Full guide:** `RUNTIME_FLOW_GUIDE.md` — detailed system architecture
- **Environment:** `.env` — service URLs and credentials
- **Settings:** `.vscode/settings.json` — Python interpreter, formatter
