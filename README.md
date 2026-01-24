# InnovaTech Take Home Assessment — LLM Chat Application

## Overview

This repo contains a full-stack LLM chat application where users can chat with multiple “agents” (Travel, Construction, General).  
It supports **real-time chat**, **persistence**, and **agent-specific UI distinction**.

- **Backend**: FastAPI + MongoDB (Motor)
- **Frontend**: Next.js (React) + Redux Toolkit + Axios + WebSocket
- **Database**: MongoDB (Docker)

For deeper architecture/workflow notes, see `Documentation.md`.

---

## Quickstart (recommended for reviewers) — Docker Compose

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

Make sure you have a `.env` file in the repo root with your Gemini API key (see Step 2 in the Docker Compose section above).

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
  - Ensure `.env` file exists in project root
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
  - Ensure Python dependencies installed (should be handled by Docker build)

---

## Additional Documentation

- `Documentation.md`: overall architecture, workflows, WebSocket protocol
- `WORKFLOW.md`: detailed code walkthrough of the chat flow
- `DB.md`: MongoDB setup and schema details
- `Backend.md`: FastAPI API endpoints and WebSocket details
- `Frontend.md`: Next.js structure and state management

---

## How this repo maps to the evaluation criteria

### Engineering fundamentals
- **Typed contracts end-to-end**: Pydantic models on the backend + TypeScript types in Redux slices.
- **Clear separation of concerns**: routes (`backend/app/routes/*`), DB wiring/indexes (`backend/app/db/mongo.py`), provider abstraction (`backend/app/services/llm/*`).
- **Reliability basics**: `/healthz`, Mongo indexes + deterministic seeding, defensive error handling for WS + DB/LLM failures.

### Backend architecture
- **FastAPI + async Mongo (Motor)** with REST for agents/conversations and WebSocket for real-time chat.
- **Conversation/message persistence** with correct ordering (`createdAt` asc; `updatedAt` desc).
- **LLM provider abstraction** (`LLM_PROVIDER=gemini|mock`) so the code stays extensible.

### Frontend architecture
- **Next.js App Router** with **Redux Toolkit** slices (`agents`, `conversations`, `messages`) and centralized networking (`Axios` + `WebSocket` client).
- **Global navigation** for switching conversations + starting a new chat; deletion updates Redux and UI consistently.

### Reasoning
- Chosen patterns favor **reviewer clarity** (explicit REST + WS contract, simple data model, minimal magic) while keeping extension points obvious (LLM providers, future tools/workflows).

### Code quality, extensibility, clarity
- Small, focused files; predictable state transitions (Redux Toolkit); consistent naming (`agentKey`, `conversationId`, timestamps).
- Documented flows in `Documentation.md` + `WORKFLOW.md`.

### Initiative and ownership
- Added reviewer-friendly operability: Docker Compose quickstart, troubleshooting guidance, health checks, and safe defaults that avoid common IPv4/IPv6 pitfalls.
