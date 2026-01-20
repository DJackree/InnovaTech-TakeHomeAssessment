# Complete Setup Guide for Beginners

This guide will walk you through setting up and running the LLM Chat Application step-by-step.

---

## Prerequisites

Before you start, make sure you have:

1. **Docker Desktop** installed and running
   - Download from: https://www.docker.com/products/docker-desktop/
   - Make sure it's **running** (you should see the Docker icon in your system tray)

2. **A Gemini API key** (free to get)
   - Go to: https://aistudio.google.com/app/apikey
   - Sign up (free account)
   - Click "Create API Key"
   - Copy the key (you'll need it in Step 2)

---

## Step-by-Step Setup

### Step 1: Open Your Terminal

- **Windows**: Open PowerShell or Git Bash
- **Mac/Linux**: Open Terminal

Navigate to your project folder:

```bash
cd C:\Users\djack\source\repos\InnovaTech-TakeHomeAssessment
```

*(Replace with your actual path if different)*

---

### Step 2: Create a `.env` File (IMPORTANT!)

You need to create a file called `.env` in the **root** of your project (same folder as `docker-compose.yml`).

**Location**: `C:\Users\djack\source\repos\InnovaTech-TakeHomeAssessment\.env`

**How to create it:**

**Option A - Using a text editor:**
1. Open Notepad (or any text editor)
2. Copy and paste this content:

```
GEMINI_API_KEY=your_actual_gemini_api_key_here
LLM_PROVIDER=gemini
GEMINI_MODEL=gemini-1.5-flash
```

3. Replace `your_actual_gemini_api_key_here` with your real Gemini API key
4. Save the file as `.env` (make sure it's exactly `.env`, not `.env.txt`)
5. Save it in: `C:\Users\djack\source\repos\InnovaTech-TakeHomeAssessment\`

**Option B - Using terminal (Windows PowerShell):**
```powershell
cd C:\Users\djack\source\repos\InnovaTech-TakeHomeAssessment
echo "GEMINI_API_KEY=your_actual_gemini_api_key_here" > .env
echo "LLM_PROVIDER=gemini" >> .env
echo "GEMINI_MODEL=gemini-1.5-flash" >> .env
```

Then edit `.env` with Notepad to replace `your_actual_gemini_api_key_here` with your real key.

**⚠️ Important**: 
- The file must be named exactly `.env` (starts with a dot)
- It must be in the **root folder** (same folder as `docker-compose.yml`)
- Replace `your_actual_gemini_api_key_here` with your real Gemini API key

---

### Step 3: Stop Any Running Containers

If you've tried running before, stop everything first:

```bash
docker compose down
```

This stops and removes any existing containers.

---

### Step 4: Build and Start Everything

Run this command from the project root:

```bash
docker compose up --build
```

**What this does:**
- Builds the backend Docker image (installs Python dependencies)
- Builds the frontend Docker image (installs Node.js dependencies)
- Starts MongoDB container
- Starts backend container
- Starts frontend container

**Expected output:**
You should see logs from all three services. Look for:
- `innova_mongo` - MongoDB starting
- `innova_backend` - Backend starting (should see "Application startup complete")
- `innova_frontend` - Frontend starting

**⏱️ First time**: This takes 2-5 minutes (downloading images, installing dependencies)

---

### Step 5: Verify Everything is Running

**Check Docker Desktop:**
1. Open Docker Desktop
2. Go to "Containers" tab
3. You should see 3 containers running:
   - `innova_mongo` (green/running)
   - `innova_backend` (green/running)
   - `innova_frontend` (green/running)

**Check in browser:**
- Frontend: http://localhost:3000
- Backend health: http://localhost:8000/healthz

If you see the frontend page, you're good! 🎉

---

## Troubleshooting

### Problem: Containers are created but not running (your issue)

**Check container logs:**

1. Open Docker Desktop
2. Click on the container name (e.g., `innova_backend`)
3. Click "Logs" tab
4. Look for error messages

**Common errors and fixes:**

#### Error: "Missing GEMINI_API_KEY" or "LLM unavailable"

**Fix**: Your `.env` file is missing or the API key is wrong.

1. Check that `.env` exists in the project root
2. Check that it contains: `GEMINI_API_KEY=your_real_key_here`
3. Make sure there are no spaces around the `=` sign
4. Restart: `docker compose down` then `docker compose up --build`

#### Error: "Port already in use" or "Address already in use"

**Fix**: Port 3000 or 8000 is already taken.

**Option 1 - Use different ports:**
```bash
BACKEND_PORT=8001 FRONTEND_PORT=3001 docker compose up --build
```
Then open: http://localhost:3001

**Option 2 - Find and stop what's using the port:**

**Windows:**
```powershell
# Find what's using port 8000
netstat -ano | findstr :8000
# Find what's using port 3000
netstat -ano | findstr :3000
```

Then stop that process or change ports.

#### Error: "Cannot connect to MongoDB" or "Database unavailable"

**Fix**: MongoDB container isn't ready yet.

1. Wait 10-20 seconds (MongoDB takes time to start)
2. Check MongoDB container logs in Docker Desktop
3. Make sure `innova_mongo` container is running (green)

#### Error: Backend crashes immediately

**Check backend logs:**
```bash
docker compose logs backend
```

**Common causes:**
- Missing `GEMINI_API_KEY` in `.env`
- Python syntax error (unlikely if you didn't change code)
- Missing dependencies (should be fixed by `--build`)

#### Error: Frontend won't build

**Check frontend logs:**
```bash
docker compose logs frontend
```

**Common causes:**
- Node.js build errors
- Missing files
- Port conflicts

**Fix**: Try rebuilding just the frontend:
```bash
docker compose build --no-cache frontend
docker compose up frontend
```

---

### Problem: "docker compose: command not found"

**Fix**: You need Docker Compose installed.

- **Windows/Mac**: Docker Desktop includes Docker Compose
- **Linux**: Install separately: `sudo apt-get install docker-compose`

---

### Problem: Docker Desktop won't start

**Fix**: 
1. Make sure Docker Desktop is installed
2. Restart your computer
3. Check if virtualization is enabled in BIOS (for Windows)
4. Make sure WSL 2 is installed (Windows)

---

## Quick Commands Reference

```bash
# Start everything
docker compose up --build

# Start in background (detached mode)
docker compose up -d --build

# Stop everything
docker compose down

# Stop and remove volumes (clean slate)
docker compose down -v

# View logs for a specific service
docker compose logs backend
docker compose logs frontend
docker compose logs mongo

# View all logs
docker compose logs

# Rebuild just one service
docker compose build --no-cache backend
docker compose build --no-cache frontend

# Restart a specific service
docker compose restart backend
```

---

## Step-by-Step: Running Backend Only (Alternative)

If Docker Compose isn't working, you can run the backend locally:

### 1. Start MongoDB in Docker

```bash
docker compose up -d mongo
```

Wait 10 seconds for MongoDB to start.

### 2. Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

*(You may need `pip3` instead of `pip` on some systems)*

### 3. Set Environment Variables

**Windows PowerShell:**
```powershell
$env:MONGO_URI="mongodb://127.0.0.1:27017"
$env:MONGO_DB_NAME="innova_chat"
$env:ALLOWED_ORIGINS="http://localhost:3000,http://127.0.0.1:3000"
$env:LLM_PROVIDER="gemini"
$env:GEMINI_API_KEY="your_gemini_api_key_here"
```

**Windows CMD:**
```cmd
set MONGO_URI=mongodb://127.0.0.1:27017
set MONGO_DB_NAME=innova_chat
set ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
set LLM_PROVIDER=gemini
set GEMINI_API_KEY=your_gemini_api_key_here
```

**Mac/Linux:**
```bash
export MONGO_URI='mongodb://127.0.0.1:27017'
export MONGO_DB_NAME='innova_chat'
export ALLOWED_ORIGINS='http://localhost:3000,http://127.0.0.1:3000'
export LLM_PROVIDER='gemini'
export GEMINI_API_KEY='your_gemini_api_key_here'
```

### 4. Run the Backend

```bash
# From the backend folder
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# OR from project root
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

You should see:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 5. Test the Backend

Open in browser: http://localhost:8000/healthz

You should see: `{"status":"ok"}`

---

## Verification Checklist

Before you consider it working, verify:

- [ ] Docker Desktop is running
- [ ] `.env` file exists in project root with `GEMINI_API_KEY=your_real_key`
- [ ] All 3 containers are running (green) in Docker Desktop
- [ ] http://localhost:8000/healthz returns `{"status":"ok"}`
- [ ] http://localhost:3000 shows the frontend (agent selection page)
- [ ] You can select an agent and start a conversation
- [ ] When you send a message, you get an AI reply (not an error)

---

## Still Having Issues?

1. **Check the logs**: `docker compose logs` (shows all services)
2. **Check individual service**: `docker compose logs backend`
3. **Restart everything**: `docker compose down` then `docker compose up --build`
4. **Check your `.env` file**: Make sure it's in the right place with the right content
5. **Check Docker Desktop**: Make sure it's actually running (not just installed)

---

## Next Steps

Once everything is running:
- See `WORKFLOW.md` to understand how the code works
- See `README.md` for more advanced options
- See `Documentation.md` for architecture details
