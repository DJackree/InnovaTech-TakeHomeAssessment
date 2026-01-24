# InnovaTech Take Home Assessment — LLM Chat Application

## Overview

This repo contains a full-stack LLM chat application where users can chat with multiple “agents” (Travel, Construction, General).  
It supports **real-time chat**, **persistence**, and **agent-specific UI distinction**.

- **Backend**: FastAPI + MongoDB (Motor)
- **Frontend**: Next.js (React) + Redux Toolkit + Axios + WebSocket
- **Database**: MongoDB (Docker)

For deeper architecture/workflow notes, see `Documentation.md`.

---

## Quickstart — Docker Compose

### Prereqs
- Docker + Docker Compose

### Gemini API key (required for real LLM responses)

This project uses **Gemini** for LLM responses (no local LLM required).

- Create an API key in `https://aistudio.google.com/app/apikey`
- Create a `.env` file in the repo root with your API key:

```bash
GEMINI_API_KEY=YOUR_KEY_HERE
LLM_PROVIDER=gemini
GEMINI_MODEL=gemini-2.5-flash
```

Optional settings (defaults shown):
- `GEMINI_MODEL` (default: `gemini-2.5-flash`)
- `GEMINI_MAX_OUTPUT_TOKENS` (default: `4096`; increase if you see truncated responses)
- `LLM_PROVIDER` (default: `gemini`; set to `mock` only if you want deterministic no-network responses)

If you see a “model not found” error on the free plan, list models available to your key and pick one that supports `generateContent`:

```bash
curl "https://generativelanguage.googleapis.com/v1/models?key=$GEMINI_API_KEY"
```

### Run everything

From repo root:

```bash
docker compose up --build
```

Open:
- Frontend: `http://localhost:3000`
- Backend health: `http://localhost:8000/healthz`

### Port overrides (if 3000/8000 are in use)

```bash
BACKEND_PORT=8001 FRONTEND_PORT=3001 docker compose up --build
```

Open:
- Frontend: `http://localhost:3001`
- Backend health: `http://localhost:8001/healthz`

---

## Running components individually (developer mode)

### Run locally (without full-stack Docker Compose)

This option runs **MongoDB in Docker**, but runs the **backend** and **frontend** directly on your machine (useful if you don’t want a full stack Docker build).

#### 1) Start MongoDB

From repo root:

```bash
docker compose up -d mongo
```

#### 2) Start the backend (FastAPI)

A `.env` file in the repo root with your Gemini API key is required (see the Docker Compose section above for setup).

From repo root:

```bash
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

Verify:

- `http://localhost:8000/healthz`

#### 3) Start the frontend (Next.js)

In a new terminal:

```bash
cd frontend
npm install
npm run dev -- --port 3000
```

Open:

- `http://localhost:3000`

---

## Troubleshooting

### Containers created but not running

**Check container logs:**
```bash
docker compose logs backend
docker compose logs frontend
docker compose logs mongo
```

**Common issues:**

- **"Missing GEMINI_API_KEY" or "LLM unavailable"**
  - Check that `.env` file exists in project root
  - Verify it contains `GEMINI_API_KEY=your_real_key_here` (no spaces around `=`)
  - Restart: `docker compose down` then `docker compose up --build`

- **"Port already in use"**
  - Use different ports: `BACKEND_PORT=8001 FRONTEND_PORT=3001 docker compose up --build`
  - Or stop the process using the port

- **"Cannot connect to MongoDB"**
  - Wait 10-20 seconds (MongoDB takes time to start)
  - Check MongoDB container is running: `docker ps | grep mongo`

- **Backend crashes immediately**
  - Check logs: `docker compose logs backend`
  - Verify `.env` file has correct `GEMINI_API_KEY`
  - Python dependencies should be installed automatically by Docker build

---

## Additional Documentation

- `Documentation.md`: overall architecture, workflows, WebSocket protocol
- `WORKFLOW.md`: detailed code walkthrough of the chat flow
- `DB.md`: MongoDB setup and schema details
- `Backend.md`: FastAPI API endpoints and WebSocket details
- `Frontend.md`: Next.js structure and state management

---

## Architecture and Design Decisions

### Engineering fundamentals

This project follows standard software engineering practices for maintainability and reliability. Data types are enforced throughout the stack, Pydantic models validate API requests and responses on the backend, while TypeScript types provide type safety in the frontend Redux state. The codebase is organized with clear boundaries: HTTP routes handle requests, database operations are centralized, and services like the LLM provider are abstracted behind interfaces. Error handling is built in at every layer, database operations catch connection failures, WebSocket handlers gracefully handle disconnections, and LLM calls surface clear error messages when API keys are missing or invalid. Health checks and database indexes help monitor the system and maintain performance under load.

### Backend architecture

The backend is built with **FastAPI** for its excellent async support and automatic API documentation. **MongoDB** stores conversations and messages, accessed through Motor's async driver to keep database operations non-blocking. REST endpoints handle standard CRUD operations for agents and conversations, while WebSockets provide real-time bidirectional communication for chat messages. This hybrid approach gives us the best of both worlds, REST for predictable resource management and WebSockets for instant message delivery.

Messages and conversations are persisted with timestamps, allowing conversations to be sorted by most recent activity and messages to maintain chronological order. The LLM integration uses a provider abstraction pattern, so the system can switch between Gemini (production) and a mock provider (testing) without changing the core chat logic. This makes it easy to add new LLM providers in the future or test the system without external API dependencies.

### Frontend architecture

The frontend uses **Next.js** with the App Router for modern React development and server-side rendering capabilities. **Redux Toolkit** manages application state across three main slices: agents (available chat assistants), conversations (chat sessions), and messages (individual chat messages). This centralized state makes it straightforward to update the UI when new messages arrive via WebSocket or when users create or delete conversations.

**Axios** handles all REST API calls, providing a consistent way to make requests and handle errors. The WebSocket client connects to the backend for real-time message delivery, with automatic reconnection logic to handle network interruptions gracefully. A global navigation bar provides easy access to switch between conversations and start new chats, with all state updates flowing through Redux to keep the UI in sync.
