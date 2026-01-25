# Backend API Documentation

## Overview

This project's backend is a **FastAPI** service that:

- Serves **REST endpoints** used by the frontend (via **Axios**)
- Persists data in **MongoDB**
- Hosts a **WebSocket** endpoint for real-time chat

This document covers the REST endpoints and the WebSocket endpoint used for real-time chat.

---

## How to run (development)

### 2) Start the backend

A `.env` file in the repo root with your configuration is required (see `README.md` for details).

From repo root:

```bash
pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

**Prerequisite**: MongoDB needs to be running. See `DB.md` for database-only instructions.

**Prerequisite**: Python 3 and pip (or a virtual environment with pip) are required to run the backend locally.

If your system doesn't have a `python` command, use `python3` instead. (this will vary based on your python setup)

**Note on host binding**: Using `--host 0.0.0.0` allows the backend to accept connections on both IPv4 (`127.0.0.1`) and IPv6 (`::1`), which is important on systems where `localhost` resolves to IPv6. This lets the frontend connect regardless of how it resolves `localhost`.

### What the backend does on startup

On startup, the API:

- Connects to MongoDB (`MONGO_URI`, `MONGO_DB_NAME`)
- Creates indexes if they don't exist
- Seeds default agents (if missing)

**Implementation note**: Uses FastAPI's `lifespan` event handler (modern approach) instead of deprecated `on_event` decorators. On shutdown, the backend cleanly disconnects from MongoDB.

**Reliability**: The backend uses configurable MongoDB connection timeouts (`serverSelectionTimeoutMS`, `connectTimeoutMS`, `socketTimeoutMS`) to prevent hanging at startup if MongoDB is unavailable. The API will start successfully and return appropriate errors (e.g., 503) on `/healthz` if MongoDB is unreachable, rather than blocking startup indefinitely.

---

## Base URL

- Local dev: `http://127.0.0.1:8000` or `http://localhost:8000` (both work when bound to `0.0.0.0`)

---

## Cross-Origin Requests (CORS)

The frontend (Next.js) will call the backend from a different origin (`http://localhost:3000` or `http://127.0.0.1:3000`), so CORS is enabled.

- Configure via: `ALLOWED_ORIGINS` (comma-separated)
- Default: `http://localhost:3000,http://127.0.0.1:3000` (includes both to avoid dev friction)
- Example: `ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000`

**CORS configuration**: Include both `localhost` and `127.0.0.1` in your CORS origins to handle cases where the browser resolves `localhost` to IPv6 (`::1`) or IPv4 (`127.0.0.1`).

---

## Data model (high level)

The backend stores data in MongoDB collections:

- **`agents`**: available agent configurations (seeded at startup)
- **`conversations`**: chat sessions scoped to a selected agent
- **`messages`**: persisted chat messages belonging to a conversation

IDs are MongoDB ObjectIds in the database, and are returned as **strings** in the API responses.

---

## Endpoints

### `GET /healthz`

**Why it exists**
- Quick smoke test and Docker/CI health checks
- Confirms the backend can reach MongoDB
- Optionally checks LLM connectivity (with `deep=true`)

**Query parameters**
- `deep` (optional, default `false`): If `true`, also checks LLM connectivity (e.g., Gemini API ping)

**Response**
- `200 OK`

Basic check (default):
```json
{ "ok": true }
```

Deep check (`?deep=true`):
```json
{
  "ok": true,
  "mongo": { "ok": true },
  "llm": {
    "provider": "gemini",
    "configured": true,
    "ok": true
  }
}
```

If Mongo is unreachable:
```json
{ "ok": false }
```

If LLM check fails (with `deep=true`):
```json
{
  "ok": false,
  "mongo": { "ok": true },
  "llm": {
    "provider": "gemini",
    "configured": true,
    "ok": false,
    "error": "API key invalid or network error"
  }
}
```

---

### `GET /agents`

**Why it exists**
- The frontend needs to render the list of available agents and their styling (color, name, description).
- Agents are seeded so the app works immediately after startup.

**Response**
- `200 OK`
- Body: array of agents

Example response:
```json
[
  {
    "id": "696bcbcb7cf0727c9476534d",
    "key": "travel",
    "name": "Travel",
    "description": "Helps plan trips, itineraries, and travel logistics.",
    "color": "#2563EB",
    "systemPrompt": "You are a helpful travel expert. Ask clarifying questions and provide practical, structured plans.",
    "toolsEnabled": []
  }
]
```

---

### `POST /conversations`

**Why it exists**
- Creates a new chat session tied to a specific agent.
- The frontend uses the returned `id` to navigate to `/chat/[id]`.

**Request**
- `Content-Type: application/json`

Body:
```json
{ "agentKey": "travel" }
```

**Response**
- `200 OK`
- Body: the created conversation

Example response:
```json
{
  "id": "696bd9d92b792e4a74b42578",
  "agentKey": "travel",
  "title": "New Travel chat",
  "createdAt": "2026-01-17T18:50:01.872857Z",
  "updatedAt": "2026-01-17T18:50:01.872857Z"
}
```

**Errors**
- `404 Agent not found` if `agentKey` does not match an existing agent.

---

### `GET /conversations`

**Why it exists**
- Powers the “sidebar/history” list of conversations in the UI.
- Returns most recently updated conversations first.

**Query params**
- `limit` (optional, default `50`, max `200`)

Example:
`GET /conversations?limit=50`

**Response**
- `200 OK`
- Body: array of conversations

Example response:
```json
[
  {
    "id": "696bd9d92b792e4a74b42578",
    "agentKey": "travel",
    "title": "New Travel chat",
    "createdAt": "2026-01-17T18:50:01.872000",
    "updatedAt": "2026-01-17T18:50:01.872000"
  }
]
```

---

### `GET /conversations/{conversationId}`

**Why it exists**
- Loads the full chat context when a user opens a conversation.
- Returns conversation metadata + all messages (sorted oldest → newest).

**Path params**
- `conversationId`: Mongo ObjectId as a string

**Response**
- `200 OK`

Example response:
```json
{
  "conversation": {
    "id": "696bd9d92b792e4a74b42578",
    "agentKey": "travel",
    "title": "New Travel chat",
    "createdAt": "2026-01-17T18:50:01.872000",
    "updatedAt": "2026-01-17T18:50:01.872000"
  },
  "messages": []
}
```

---

### `DELETE /conversations/{conversationId}`

**Why it exists**
- Allows users to delete a conversation from the UI.
- Deleting a conversation also deletes all related messages.

**Response**
- `204 No Content`

**Errors**
- `404 Conversation not found` if `conversationId` is invalid or missing.

---

## WebSocket Endpoint

### `WS /ws/conversations/{conversationId}`

**Why it exists**
- Enables real-time bidirectional communication for chat
- Allows the frontend to send user messages and receive assistant responses immediately
- Supports streaming responses from the LLM

**Connection**
- Connect to: `ws://127.0.0.1:8000/ws/conversations/{conversationId}`
- Replace `{conversationId}` with a valid conversation ID (MongoDB ObjectId string)

**Client → Server**
```json
{
  "type": "user_message",
  "content": "Hello, I need help planning a trip to Paris"
}
```

**Server → Client**

On connection:
```json
{ "type": "ready", "conversationId": "...", "agentKey": "travel" }
```

On validation/processing errors:
```json
{ "type": "error", "message": "..." }
```

On new messages:
```json
{
  "type": "message",
  "message": {
    "id": "...",
    "conversationId": "...",
    "agentKey": "travel",
    "role": "assistant",
    "content": "I'd be happy to help you plan your trip to Paris!",
    "createdAt": "2026-01-17T18:50:01.872000Z"
  }
}
```

**Notes**
- The backend broadcasts to all clients connected to the same conversation.
- Messages are persisted to MongoDB and are available after refresh via `GET /conversations/{conversationId}`.

**Current Implementation**
- Uses Gemini LLM provider (configurable via `LLM_PROVIDER` env var)
- Messages are persisted to MongoDB automatically
- Supports real-time responses via WebSocket
- **Tool system (Level 1 bonus)**: Agents can use tools (unit converter, calculator, weather) that run before LLM calls
- Tool results are persisted as `role: "tool"` messages and included in LLM context
- **Workflow agent (Level 2 bonus)**: The seeded `travel-workflow` agent routes messages through a **LangGraph** workflow (collect constraints → validate with tools → produce a structured plan)

**Tool Messages**
When an enabled tool matches a user message, the backend:
1. Runs the tool (e.g., `unit_converter`, `calculator`)
2. Persists a tool message with `role: "tool"`
3. Broadcasts the tool message to all clients
4. Injects tool output into the LLM context
5. The LLM can then incorporate tool results into its response

**Tool validation (Agent.toolsEnabled)**
Agent configuration includes a `toolsEnabled` array (e.g., `["unit_converter", "calculator"]`).

- The backend **validates** `toolsEnabled` on agent **create/update** against the tool registry.
- The "allowed tool keys" list is **not hardcoded in the routes**, it is **derived from the tool registry** in `backend/app/services/tools/__init__.py` (the `_TOOLS` mapping).

**How to add a new tool so it’s automatically allowed**
1. Create your tool function in `backend/app/services/tools/` (same pattern as `calculator.py` / `unit_converter.py`)
2. Register it by adding it to `_TOOLS` in `backend/app/services/tools/__init__.py`

Once it’s registered in `_TOOLS`, it automatically appears in `TOOL_KEYS`, and `POST /agents` / `PUT /agents/{agentId}` will accept it in `toolsEnabled` with no other changes.


**Workflow agents (LangGraph)**

**Output length / truncation**

- Gemini responses are subject to `maxOutputTokens`. Long itineraries may require increasing `GEMINI_MAX_OUTPUT_TOKENS` (default: `4096`).

This project also supports a workflow-based agent implemented with **LangGraph**.

- **Seeded workflow agent**: `travel-workflow` (see `backend/app/db/mongo.py`)
- **Workflow implementation**: `backend/app/services/workflows/travel_planner.py`
- **Routing logic**: `backend/app/routes/ws.py` checks `agentKey == "travel-workflow"` and runs the LangGraph workflow instead of a single LLM call.

**What the travel workflow does (per user message)**
1. Extracts constraints (destination/dates/budget/etc.) via the configured LLM
2. If destination is missing, asks a clarifying question
3. If `weather` is enabled, fetches weather (Open-Meteo) and persists a `role: "tool"` message before the assistant reply
4. Generates a structured plan using the tool output as additional context

**How to add another workflow agent**
1. Create a workflow module under `backend/app/services/workflows/` (similar to `travel_planner.py`)
2. Seed (or create via UI) an agent that you want to be workflow-based (e.g., `key: "my-workflow"`)
3. Update `backend/app/routes/ws.py` routing logic to detect that agent key and call your workflow runner

Example tool message:
```json
{
  "type": "message",
  "message": {
    "id": "...",
    "conversationId": "...",
    "agentKey": "construction",
    "role": "tool",
    "content": "Tool results:\n- unit_converter: 10 ft = 3.048 m",
    "createdAt": "2026-01-17T18:50:01.872000Z",
    "metadata": {
      "toolResults": [
        {
          "tool": "unit_converter",
          "summary": "unit_converter: 10 ft = 3.048 m",
          "data": {"value": 10, "from": "ft", "to": "m", "result": 3.048}
        }
      ]
    }
  }
}
```

---

## Notes / design choices

- **ObjectId handling**: IDs are stored as `ObjectId` in MongoDB but returned as strings via API.
- **Sorting**:
  - Conversations: `updatedAt` descending
  - Messages: `createdAt` ascending

