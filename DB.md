# Database Documentation

## Overview

This application uses **MongoDB 7** as the persistence layer. The database runs in a Docker container and stores chat conversations, messages, and agent configurations.

---

## Database Version

- **MongoDB**: `7` (latest stable)
- **Image**: `mongo:7` (official MongoDB Docker image)
- **Driver**: `motor` (async MongoDB driver for Python/FastAPI)

---

## Running the Database

### Using Docker Compose (Recommended)

The database is defined in `docker-compose.yml`. To start it:

```bash
docker compose up -d mongo
```

**What this command does:**
- Pulls the `mongo:7` image if not already present
- Creates a container named `innova_mongo`
- Exposes MongoDB on port `27017` (host → container mapping)
- Creates a persistent volume `mongo_data` at `/data/db` inside the container
- Sets the default database name to `innova_chat` (via `MONGO_INITDB_DATABASE`)
- Runs a healthcheck every 10 seconds to verify MongoDB is responding

### Verify It's Running

```bash
docker ps --filter "name=innova_mongo"
```

You should see the container with status "Up" and ports `0.0.0.0:27017->27017/tcp`.

### Stop the Database

```bash
docker compose stop mongo
```

### Remove the Database (⚠️ deletes all data)

```bash
docker compose down -v mongo
docker compose down -v
```

The `-v` flag removes the persistent volume, so all data will be lost.

---

## Connection Details

### Connection String

- **Local (from host machine)**: `mongodb://127.0.0.1:27017` or `mongodb://localhost:27017` (both work)
- **From Docker container**: `mongodb://mongo:27017` (service name in docker-compose)
- **Database name**: `innova_chat`

**Note**: Using `127.0.0.1` instead of `localhost` ensures IPv4 connections and avoids potential IPv6 resolution issues on some systems.

### Environment Variables

The backend reads these from environment variables (with defaults):

- `MONGO_URI`: Connection string (default: `mongodb://localhost:27017`, but `mongodb://127.0.0.1:27017` is recommended for consistency)
- `MONGO_DB_NAME`: Database name (default: `innova_chat`)

These are configured in `backend/app/core/config.py` and can be overridden via `.env` file or environment variables.

---

## Database Schema

### Collections

#### 1. `agents`
Stores available AI agents and their configuration.

**Schema:**
```javascript
{
  _id: ObjectId,
  key: String (unique),           // e.g., "travel", "construction"
  name: String,                   // Display name
  description: String,            // Agent description
  color: String,                  // Hex color for UI (e.g., "#2563EB")
  systemPrompt: String,           // LLM system prompt
  toolsEnabled: Array[String],     // Tool keys (for bonus features)
  createdAt: ISODate,
  updatedAt: ISODate
}
```

**Indexes:**
- `key` (unique) - Ensures no duplicate agent keys

**Default Agents:**
- `travel` - Travel planning expert (blue: #2563EB)
- `construction` - Construction expert (brown: #B45309)
- `general` - General purpose assistant (green: #16A34A)

#### 2. `conversations`
Stores chat sessions with agents.

**Schema:**
```javascript
{
  _id: ObjectId,
  agentKey: String,               // Reference to agents.key
  title: String (optional),       // Auto-generated or user-set
  createdAt: ISODate,
  updatedAt: ISODate
}
```

**Indexes:**
- `updatedAt` - For sorting conversations by most recent

#### 3. `messages`
Stores individual chat messages.

**Schema:**
```javascript
{
  _id: ObjectId,
  conversationId: ObjectId,       // Reference to conversations._id
  agentKey: String,               // Which agent responded
  role: String,                    // "user" | "assistant" | "system" | "tool"
  content: String,                // Message text
  createdAt: ISODate,
  metadata: Object (optional)     // Token usage, tool calls, tool results, etc.
}
```

**Note on `role` field:**
- `"user"`: User messages
- `"assistant"`: AI assistant replies
- `"system"`: System messages (rare, used for internal prompts)
- `"tool"`: Tool execution results (Level 1 bonus) - contains tool output in `content` and structured data in `metadata.toolResults`

**Indexes:**
- Compound: `(conversationId, createdAt)` - For efficient message retrieval per conversation

---

## Connecting to the Database

### MongoDB Compass (GUI - Recommended for Visual Inspection)

1. **Download**: https://www.mongodb.com/try/download/compass
2. **Connection String**: `mongodb://127.0.0.1:27017` or `mongodb://localhost:27017`
3. **Database**: `innova_chat`
4. **Connect** and browse collections visually

**Note**: If you encounter connection issues with `localhost`, try using `127.0.0.1` instead.

**What you can do:**
- View all documents in each collection
- Run queries and filters
- See indexes
- Edit documents (be careful in production!)

---

## Database Initialization

When the FastAPI backend starts, it automatically:

1. **Connects** to MongoDB (via `connect_mongo()` in startup)
2. **Creates indexes** (if they don't exist):
   - `agents.key` (unique)
   - `conversations.updatedAt`
   - `messages(conversationId, createdAt)` (compound)
3. **Seeds default agents** (if they don't exist):
   - Uses `update_one` with `upsert=True` and `$setOnInsert` to avoid duplicates

This happens in `backend/app/db/mongo.py` → `init_indexes_and_seed()`.

**Safe to run multiple times** - indexes are idempotent, and seeding uses upsert logic.

---

## Data Persistence

### Volume Mounting

The database data is stored in a Docker volume named `mongo_data`. This means:

- **Data persists** even if you stop/restart the container
- **Data is lost** only if you run `docker compose down -v` (removes volume)

### Volume Location

Docker manages the volume. To see where it's stored:

```bash
docker volume inspect innova-tech-takehomeassessment_mongo_data
```

On Linux, it's typically at `/var/lib/docker/volumes/...`.

### Backup (Optional)

To backup the database:

```bash
docker exec innova_mongo mongodump --out /data/backup --db innova_chat
docker cp innova_mongo:/data/backup ./backup
```

To restore:

```bash
docker cp ./backup innova_mongo:/data/backup
docker exec innova_mongo mongorestore /data/backup --db innova_chat
```

---

## Health Check

The backend provides a health endpoint to verify database connectivity:

```bash
curl http://localhost:8000/healthz
```

Returns:
```json
{"ok": true}
```

If the database is unreachable, it returns `{"ok": false}`.

---

## Troubleshooting

### MongoDB won't start

```bash
# Check if port 27017 is already in use
netstat -an | grep 27017  # Linux/Mac
netstat -ano | findstr 27017  # Windows

# Check Docker logs
docker logs innova_mongo

# Restart the container
docker compose restart mongo
```

### Can't connect from code

1. Verify MongoDB is running: `docker ps | grep mongo`
2. Check connection string matches: `mongodb://localhost:27017`
3. Verify database name: `innova_chat`
4. Check backend logs for connection errors

### Data not persisting

- Ensure the volume exists: `docker volume ls | grep mongo_data`
- Check volume mount in `docker-compose.yml`
- Verify you're not using `docker compose down -v` (removes volumes)

### Reset database (start fresh)

```bash
# Stop and remove container + volume
docker compose down -v mongo
docker compose down -v

# Start fresh
docker compose up -d mongo

# Backend will re-seed agents on next startup
```

---

## Quick Reference

| Item | Value |
|------|-------|
| Version | MongoDB 7 |
| Container Name | `innova_mongo` |
| Port | `27017` |
| Database Name | `innova_chat` |
| Connection String | `mongodb://127.0.0.1:27017` or `mongodb://localhost:27017` |
| Collections | `agents`, `conversations`, `messages` |
| Driver (Backend) | `motor` (async) |
| Volume | `mongo_data` (persistent) |
