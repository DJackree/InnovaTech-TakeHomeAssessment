# Frontend Documentation

## Overview

The frontend is a **Next.js (React)** application located in `frontend/`. It uses:

- **Redux** (via Redux Toolkit + react-redux) for state management
- **Axios** for REST API requests to the backend
- Native **WebSocket** for real-time chat updates

This document explains how to run the frontend, how it communicates with the backend, and how the state/UI is structured.

---

## Prerequisites

- Node.js (LTS recommended)
- npm (comes with Node.js)
- Backend running (FastAPI) and MongoDB available (see `Backend.md` and `DB.md`)

---

## Running the frontend (development)

From the repo root:

```bash
cd frontend
npm install
npm run dev -- --port 3000
```

Open:

- `http://localhost:3000`

---

## Environment variables

The frontend expects the backend URLs via environment variables.

See `frontend/env.example`:

- `NEXT_PUBLIC_API_BASE_URL`
  - Example: `http://localhost:8000`
  - Used by Axios for REST calls (e.g., `/agents`, `/conversations`)
- `NEXT_PUBLIC_WS_URL`
  - Example: `ws://127.0.0.1:8000`
  - Used to connect to the backend WebSocket (e.g., `/ws/conversations/{id}`)

### Important notes

- Variables must start with `NEXT_PUBLIC_` to be available in the browser.
- If you don't set env vars, defaults are used:
  - API: `http://127.0.0.1:8000` (uses `127.0.0.1` instead of `localhost` to avoid IPv6 resolution issues on some systems)
  - WS: `ws://127.0.0.1:8000` (same reason as above)

**Note on localhost vs 127.0.0.1**: The frontend defaults to `127.0.0.1` for the API base URL to ensure consistent IPv4 connections. If your backend is bound to `0.0.0.0`, both `localhost` and `127.0.0.1` will work, but using `127.0.0.1` avoids potential IPv6 resolution issues.

---

## Routes (pages)

### `/`

Home screen:

- Loads **agents** via `GET /agents`
- Loads **conversations** via `GET /conversations`
- Allows creating a new conversation via `POST /conversations`
- Displays existing conversations and links to `/chat/[conversationId]`

### `/chat/[conversationId]`

Chat screen:

- Loads initial message history via `GET /conversations/{conversationId}`
- Connects to WebSocket:
  - `WS /ws/conversations/{conversationId}`
- Sends user messages over WebSocket:
  - `{ "type": "user_message", "content": "..." }`
- Receives new messages over WebSocket:
  - `{ "type": "message", "message": { ... } }`

---

## Networking

### Axios

Axios is centralized in:

- `frontend/src/api/axios.ts`

It creates an Axios client with `baseURL = NEXT_PUBLIC_API_BASE_URL`.

### WebSocket

WebSocket connection logic lives in:

- `frontend/src/ws/chatSocket.ts`

It connects to:

- `${NEXT_PUBLIC_WS_URL}/ws/conversations/${conversationId}`

When messages arrive, it dispatches Redux actions to append them to the store.

---

## State management (Redux)

Redux store setup:

- `frontend/src/store/store.ts`
- Provider wrapper:
  - `frontend/src/store/provider.tsx`
  - Mounted in `frontend/src/app/layout.tsx`

Typed hooks:

- `frontend/src/store/hooks.ts`

### Slices

#### `agentsSlice`

File: `frontend/src/store/slices/agentsSlice.ts`

- Loads agents from `GET /agents`
- State:
  - `agents: Agent[]`
  - `status: idle|loading|succeeded|failed`
  - `error?: string`

#### `conversationsSlice`

File: `frontend/src/store/slices/conversationsSlice.ts`

- Loads conversations from `GET /conversations`
- Creates conversations via `POST /conversations`
- State:
  - `conversations: Conversation[]`
  - `status`, `error`

#### `messagesSlice`

File: `frontend/src/store/slices/messagesSlice.ts`

- Loads message history via `GET /conversations/{id}`
- Appends messages received from WebSocket via `upsertMessage`
- State:
  - `messagesByConversationId: Record<string, Message[]>`
  - `status`, `error`

**Message Types:**
- `role: "user"` - User messages
- `role: "assistant"` - AI assistant replies
- `role: "tool"` - Tool execution results (Level 1 bonus)

---

## Real-time behavior (high level)

1. User creates a conversation (REST) and navigates to `/chat/[id]`
2. Chat page loads history (REST)
3. Chat page opens a WebSocket to the backend
4. User sends a message (WebSocket)
5. Backend persists + broadcasts:
   - user message
   - assistant message (Gemini, by default)
6. Frontend updates immediately from WS events

---

## Navigation + conversation management

The app includes a global navigation bar (rendered in `frontend/src/app/layout.tsx` via `frontend/src/components/AppShell.tsx`) that supports:
- Switching between conversations
- Starting a new chat (goes to `/`)
- Deleting the active conversation

---

## WebSocket events (frontend expectations)

The frontend expects the backend WebSocket to emit JSON messages with a `type` field:

- `ready`: indicates the socket is ready for use
- `error`: indicates a recoverable error (e.g., invalid payload)
- `message`: a persisted chat message to append to the conversation

---

## Styling / UI notes

The app currently uses the default create-next-app styling (Tailwind is installed by the template).

Agent-specific visual styling is implemented by consuming `Agent.color` returned from `GET /agents`:
- Conversation list: colored dot + agent name
- Chat header: agent badge
- Assistant messages: colored border + subtle tinted background

**Tool Messages (Level 1 bonus):**
- Tool messages (`role: "tool"`) are displayed with a distinct style (gray background, italic text)
- They appear between user messages and assistant replies
- This makes it clear when tools were used to supplement the LLM

---

## Troubleshooting

### "Failed to load agents" / Axios "Network Error"

Common causes:

- Backend not running on `http://127.0.0.1:8000` or `http://localhost:8000`
- CORS blocked (frontend opened on `127.0.0.1:3000` but backend only allows `localhost:3000`, or vice versa)
- Wrong `NEXT_PUBLIC_API_BASE_URL`
- IPv6/IPv4 resolution mismatch (browser resolves `localhost` to `::1` but backend only listens on IPv4)

Fix:

- Ensure backend is up: `GET http://127.0.0.1:8000/healthz`
- Ensure backend is bound to `0.0.0.0` (not just `127.0.0.1`) to accept both IPv4 and IPv6 connections
- Ensure backend CORS includes:
  - `http://localhost:3000`
  - `http://127.0.0.1:3000`
- Confirm `NEXT_PUBLIC_API_BASE_URL` matches your backend URL (default is `http://127.0.0.1:8000`)
- If using `localhost` in the frontend, ensure your system resolves it consistently (or use `127.0.0.1` instead)

### WebSocket not connecting

Common causes:

- Wrong `NEXT_PUBLIC_WS_URL`
- Backend not running / WS route not available
- Conversation ID invalid

Fix:

- Verify WS endpoint exists: `WS /ws/conversations/{conversationId}`
- Check browser DevTools → Network → WS for connection details

### Port already in use

- Frontend default is `3000`
- Backend default is `8000`
- Mongo default is `27017`

If `3000` is in use:

```bash
npm run dev -- --port 3001
```

Then update backend CORS and your local expectations accordingly.

---

## What’s next (typical improvements)

- Agent-themed UI (use `Agent.color` to tint header / badge)
- Better loading states and empty states
- Auto-scroll to newest message in chat
- Streaming tokens (optional)

