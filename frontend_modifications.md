# Frontend Modifications

## What was wrong and what was fixed

**Problem 1 — `onSend` never called the backend**
`onSend` was calling `makeDemoAgentOutput()` locally for every query, never touching the backend. Fixed by wiring it to `POST /api/agent/chat`, parsing the `ChatTurn` response, and falling back to the demo output if the backend is unreachable.

**Problem 2 — Field name mismatch (snake_case vs camelCase)**
The frontend `types.ts` uses camelCase (`contractVersion`, `followUpQuestions`, `createdAt`, `agentOutput`) but the backend Pydantic models were serializing as snake_case. Fixed by introducing a `_CamelModel` base class with `alias_generator=to_camel`, applied to all models. `DiagramEdge` keeps its manual `"from"`/`"to"` aliases which take precedence. FastAPI's `/chat` route now sets `response_model_by_alias=True`.

**Problem 3 — No route from frontend to backend**
No proxy existed, so the frontend had no path to reach the backend. Fixed by adding a Next.js rewrite that maps `/api/agent/*` → `http://localhost:8000/*`, configurable via `AGENT_URL` env var.

**Bonus — loading state**
`MessageComposer` had no awareness of in-flight requests. Fixed by adding an `isLoading` prop that disables the send button and shows "Thinking…" while the agent is running.

---

## Files modified

| File | Change |
|---|---|
| `src/agent/models/output_contract.py` | Added `_CamelModel` base with `alias_generator=to_camel`; applied to all models |
| `src/agent/main.py` | Added `response_model_by_alias=True` to the `/chat` route |
| `src/frontend/next.config.ts` | Added `rewrites()` proxying `/api/agent/*` → backend |
| `src/frontend/app/page.tsx` | Wired `onSend` to fetch `/api/agent/chat`; added `isLoading` state and `sessionId` ref |
| `src/frontend/components/MessageComposer.tsx` | Added `isLoading` prop; disables send and shows "Thinking…" |
