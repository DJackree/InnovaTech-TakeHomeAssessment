# Project Documentation (Architecture + Workflows)

## Purpose

This document describes the **overall system design**, **workflows**, and **engineering patterns** used in this project.  
Component-specific “how to run” instructions live in:

- `DB.md` (MongoDB only)
- `Backend.md` (FastAPI only)
- `Frontend.md` (Next.js only)

---

## High-level architecture

**Frontend (Next.js + Redux + Axios + WebSocket)**  
- Uses **Axios** for REST endpoints (`/agents`, `/conversations`, etc.)
- Uses **WebSocket** for real-time chat updates (`/ws/conversations/{conversationId}`)
- Uses **Redux Toolkit** to manage agents, conversations, and messages

**Backend (FastAPI + MongoDB via Motor)**  
- REST API for listing agents and managing conversations
- WebSocket endpoint for real-time chat (broadcast to all clients in a conversation)
- Persists messages and conversations in MongoDB
- Seeds default agents at startup

**Database (MongoDB)**  
Collections:
- `agents`
- `conversations`
- `messages`

---

## Core workflows

### 1) Start a new conversation
1. Frontend loads agents: `GET /agents`
2. User selects an agent and clicks “Start”
3. Frontend creates a conversation: `POST /conversations { agentKey }`
4. Frontend navigates to `/chat/[conversationId]`

### 2) Load a conversation (history)
1. Chat page loads persisted state: `GET /conversations/{conversationId}`
2. Frontend renders message history (sorted oldest → newest)

### 3) Real-time messaging (WebSocket)
1. Chat page connects:
   - `WS /ws/conversations/{conversationId}`
2. Server sends:
   - `{ "type": "ready", "conversationId": "...", "agentKey": "..." }`
3. User sends:
   - `{ "type": "user_message", "content": "..." }`
4. Backend:
   - persists user message
   - generates assistant reply using **Gemini LLM**
   - persists assistant message
   - broadcasts both messages to all connected clients
5. Frontend:
   - appends incoming `{ type: "message" }` events into Redux state
   - auto-scrolls to the latest message

---

## WebSocket protocol (contract)

### Client → Server
- **Send a user message**

```json
{ "type": "user_message", "content": "Hello" }
```

### Server → Client
- **Connection ready**

```json
{ "type": "ready", "conversationId": "...", "agentKey": "travel" }
```

- **New message**

```json
{ "type": "message", "message": { "...": "..." } }
```

- **Recoverable error**

```json
{ "type": "error", "message": "..." }
```

---

## UI/UX patterns

### Agent visual distinction (base requirement)
The UI renders **agent-specific styling** from `Agent.color`:
- Conversation list: colored dot + agent name
- Chat header: agent badge with colored dot
- Assistant messages: colored border + subtle tinted background

This design makes agent identity obvious without relying on text alone.

---

## State management (Redux Toolkit)

### Slices
- **Agents**
  - Loaded once via `GET /agents`
  - Stored by key and used for display/styling
- **Conversations**
  - Loaded via `GET /conversations`
  - Created via `POST /conversations`
- **Messages**
  - History loaded via `GET /conversations/{id}`
  - Real-time messages appended from WebSocket events

### Why Redux here
- Predictable state transitions
- Centralized message store per conversation
- Easy to extend for streaming, retries, “typing…” indicators, etc.

---

## Backend patterns

### Layering
- **Routes**: thin HTTP/WS handlers
- **DB module**: shared Mongo connection + seed/index initialization
- **LLM service**: Gemini provider (configurable via `LLM_PROVIDER` env var; supports `gemini` or `mock`)

### Persistence + ordering
- Conversations sorted by `updatedAt` (most recent first)
- Messages sorted by `createdAt` (oldest first)

### Resilience
- Mongo-related exceptions are handled so clients get a stable response (e.g., 503 for DB unavailable).

---

## Tool system (Level 1 bonus - implemented)

The application includes a tool framework that allows agents to use offline tools (e.g., unit converter, calculator) to supplement LLM responses.

**How it works:**
1. Agents can have `toolsEnabled: ["unit_converter", "calculator"]` configured
2. When a user message matches a tool's pattern (regex-based), the tool runs **before** the LLM call
3. Tool results are persisted as `role: "tool"` messages and broadcast to clients
4. Tool output is injected into the LLM context as additional "user" context
5. The LLM can then incorporate tool results into its response

**Implementation:**
- Tool registry: `backend/app/services/tools/__init__.py`
- Tools: `backend/app/services/tools/unit_converter.py`, `backend/app/services/tools/calculator.py`, `backend/app/services/tools/weather.py`
- Integration: `backend/app/routes/ws.py` (lines 184-204 for tool execution and broadcasting)
- Frontend display: Tool messages are rendered distinctly in the chat UI

**Example:** User says "convert 10 ft to m" → tool runs → tool message appears → LLM sees tool result → LLM responds with conversion.

## Extensibility notes (future work)

- ✅ **Workflow-based agent using LangGraph (bonus level 2)**: Implemented (`travel-workflow` agent)
- ✅ **Weather tool**: Implemented (Open-Meteo integration)
- Add search, pagination (bonus level 0 polish)
- Support additional LLM providers via the existing provider abstraction
- Add more tools (API lookups, etc.)

