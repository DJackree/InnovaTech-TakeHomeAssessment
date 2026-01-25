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

**Important:** Create a `.env` file in the **root of the project** (same directory as `README.md` and `docker-compose.yml`).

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

### Prerequisites (local run)

- Python 3 + pip (or a virtual environment with pip)
- Node.js + npm
- A MongoDB instance available (Docker or your own instance)

You can run the backend and frontend directly on your machine instead of using Docker Compose. You have two options for MongoDB:

### Option A: MongoDB in Docker (simplest)

This runs MongoDB in Docker but runs the backend and frontend directly on your machine.

#### 1) Start MongoDB

From repo root:

```bash
docker compose up -d mongo
```

#### 2) Start the backend (FastAPI)

A `.env` file in the repo root with your Gemini API key is required (see the Docker Compose section above for setup).

From repo root:

```bash
pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

If your system doesn't have a `python` command, use `python3` instead. (this will vary based on your python setup)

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

### Option B: Use your own MongoDB instance

If you already have MongoDB running locally or want to use a remote MongoDB instance, configure the app to connect to it.

#### 1) Configure the connection

Create or update your `.env` file in the repo root:

```bash
# MongoDB connection (adjust if your MongoDB is on a different host/port)
MONGO_URI=mongodb://localhost:27017
MONGO_DB_NAME=innova_chat

# Gemini API key (required)
GEMINI_API_KEY=YOUR_KEY_HERE
LLM_PROVIDER=gemini
GEMINI_MODEL=gemini-2.5-flash
```

**Connection string examples:**
- Local MongoDB: `mongodb://localhost:27017`
- Custom port: `mongodb://localhost:27018`
- Remote MongoDB: `mongodb://username:password@host:27017/dbname`
- MongoDB Atlas (cloud): `mongodb+srv://username:password@cluster.mongodb.net/innova_chat`

#### 2) Start the backend (FastAPI)

From repo root:

```bash
# Install Python dependencies if you haven't already
pip install -r backend/requirements.txt

# Start the backend
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

If your system doesn't have a `python` command, use `python3` instead. (this will vary based on your python setup)


The backend will connect to your MongoDB instance using the `MONGO_URI` from your `.env` file.

Verify:

- `http://localhost:8000/healthz` (should return `{"ok": true}` if MongoDB is reachable)

#### 3) Start the frontend (Next.js)

In a new terminal:

```bash
cd frontend
npm install
npm run dev -- --port 3000
```

Open:

- `http://localhost:3000`

**Note:** The backend will automatically create the required indexes and seed default agents when it first connects to MongoDB, so no manual database setup is needed.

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
  - If using Docker: Wait 10-20 seconds (MongoDB takes time to start), then check MongoDB container is running: `docker ps | grep mongo`
  - If using your own MongoDB instance:
    - Verify MongoDB is running: `mongosh --eval "db.adminCommand('ping')"` (or `mongo` on older versions)
    - Check that `MONGO_URI` in your `.env` file matches your MongoDB connection details
    - Verify the port is correct (default is `27017`)
    - If using authentication, ensure username/password are correct in the connection string
    - Check MongoDB logs for connection errors

- **Backend crashes immediately**
  - Check logs: `docker compose logs backend`
  - Verify `.env` file has correct `GEMINI_API_KEY`
  - Python dependencies should be installed automatically by Docker build

- **"Permission denied" when running docker compose (Linux)**
  - This happens when your user doesn't have permission to access the Docker daemon socket
  - Add your user to the docker group:
    ```bash
    sudo usermod -aG docker $USER
    ```
  - Log out and log back in (or run `newgrp docker`) for the change to take effect
  - Verify it works: `docker ps` (should run without sudo)
  - Alternative (not recommended): Use `sudo docker compose up --build`, but this can cause file permission issues

- **MongoDB container fails to start (Linux VM)**
  - MongoDB requires AVX (Advanced Vector Extensions) CPU instructions
  - If running Linux in a VM, AVX may not be enabled by default
  - Check if AVX is available: `grep avx /proc/cpuinfo` (should show `avx` in the flags)
  - Enable AVX in your VM settings (varies by hypervisor):
    - **VirtualBox**: Settings → System → Processor → Enable "Enable Nested VT-x/AMD-V" and "Enable PAE/NX"
    - **VMware**: VM Settings → Processors → Enable "Virtualize Intel VT-x/EPT or AMD-V/RVI"
    - **Hyper-V**: Enable "Virtualization Based Security" in VM settings
  - After enabling, restart the VM and try `docker compose up --build` again
  - If AVX cannot be enabled, MongoDB 7 may not work. Consider using MongoDB 6 or running MongoDB outside Docker

---

## Additional Documentation

- `Documentation.md`: overall architecture, workflows, WebSocket protocol
- `WORKFLOW.md`: detailed code walkthrough of the chat flow (USED FOR PERSONAL learning)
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

### Tool integration approaches

This project implements two different approaches for enhancing LLM capabilities with external tools:

**1. Simple pattern-matching tools** (unit converter, calculator, weather)
- **How it works**: Tools use regex pattern matching to detect relevant user messages (e.g., "convert 10 ft to m" triggers the unit converter). When a match is found, the tool executes immediately before the LLM call, and its results are injected into the LLM context as additional user input.
- **Use case**: Best for deterministic, single-step operations that don't require complex reasoning or multi-step workflows.
- **Implementation**: Tools are registered in `backend/app/services/tools/__init__.py` and run synchronously in the WebSocket handler before calling the LLM.

**2. LangGraph workflow agents** (travel-workflow)
- **How it works**: Uses LangGraph to orchestrate a multi-step stateful workflow. The workflow can extract constraints, ask clarifying questions, fetch external data (like weather), and generate structured plans through multiple LLM calls with conditional routing between steps.
- **Use case**: Best for complex, multi-step tasks that require reasoning, validation, and structured output (e.g., travel planning that needs to collect information, validate it, fetch weather, and produce a detailed itinerary).
- **Implementation**: Workflow is defined as a graph in `backend/app/services/workflows/travel_planner.py` with nodes for extraction, clarification, tool execution, and plan generation. The WebSocket handler routes workflow agents through this graph instead of a direct LLM call.

Both approaches can be combined: workflow agents can still use simple tools (like the weather tool) within their workflow steps, demonstrating the flexibility of the architecture.
