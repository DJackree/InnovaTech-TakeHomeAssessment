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
- Provide it to Docker Compose (either option works):

**Option A — export env var**

```bash
export GEMINI_API_KEY='YOUR_KEY_HERE'
```

**Option B — create a `.env` file in the repo root**

```bash
GEMINI_API_KEY=YOUR_KEY_HERE
```

Optional knobs:
- `GEMINI_MODEL` (default: `gemini-1.5-flash`)
- `LLM_PROVIDER` (default: `gemini`; set to `mock` only if you want deterministic no-network responses)

If you see a “model not found” error on the free plan, list models available to your key and pick one that supports `generateContent`:

```bash
curl "https://generativelanguage.googleapis.com/v1beta/models?key=$GEMINI_API_KEY"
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

From repo root:

```bash
export MONGO_URI='mongodb://127.0.0.1:27017' MONGO_DB_NAME='innova_chat' ALLOWED_ORIGINS='http://localhost:3000,http://127.0.0.1:3000'
export LLM_PROVIDER='gemini' GEMINI_API_KEY='YOUR_KEY_HERE'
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

For deeper component-only notes, see: `DB.md`, `Backend.md`, `Frontend.md`.

---

## Helpful docs

- `Documentation.md`: overall architecture, workflows, WS contract, full-stack run
- `DB.md`: MongoDB only
- `Backend.md`: FastAPI only
- `Frontend.md`: Next.js only

