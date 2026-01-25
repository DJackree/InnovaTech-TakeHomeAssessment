# LLM Chat Workflow Walkthrough

This document explains the **end-to-end flow** of how a user message becomes an AI-generated reply using Gemini.

---

## High-Level Flow

```
User types message → Frontend sends WebSocket → Backend receives → 
Save user message → Load conversation history → Load toolsEnabled → 
Run tools (if enabled) → Route to workflow OR call LLM directly → 
Save assistant reply → Broadcast both messages → Frontend displays
```

---

## Step-by-Step Breakdown

### **Step 1: Configuration & Setup**

**File: `backend/app/core/config.py`** (lines 1-24)

When the backend starts, it reads environment variables:

```python
# Lines 13-21: LLM configuration settings
llm_provider: str = "gemini"            # Which LLM to use: "gemini" or "mock"
gemini_api_key: str | None = None      # Your Gemini API key (from env)
gemini_base_url: str = "https://generativelanguage.googleapis.com"
gemini_model: str = "gemini-2.5-flash"  # Which Gemini model to use
```

**What this does:**
- Reads `LLM_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL` from environment
- Defaults to Gemini if not specified
- These values are used later to initialize the LLM client

---

### **Step 2: LLM Provider Selection**

**File: `backend/app/services/llm/__init__.py`** (lines 29-50)

When the backend needs to generate a reply, it calls `get_llm()`:

```python
# Line 29-50: Factory function that returns the right LLM
def get_llm() -> LLM:
    # Creates instances of GeminiLLM and MockLLM (singleton pattern)
    # Returns GeminiLLM if LLM_PROVIDER="gemini" (default)
    # Returns MockLLM if LLM_PROVIDER="mock"
```

**What this does:**
- Creates a `GeminiLLM` instance with your API key
- Creates a `MockLLM` instance as fallback
- Returns the one specified by `LLM_PROVIDER` env var
- This is called **once per request** in the WebSocket handler

---

### **Step 3: WebSocket Connection Established**

**File: `backend/app/routes/ws.py`** (lines 51-78)

When a user opens a chat page, the frontend connects to:

```
ws://127.0.0.1:8000/ws/conversations/{conversation_id}
```

Note: the frontend defaults to `127.0.0.1` to avoid `localhost` resolving to IPv6 (`::1`) on some systems.

```python
# Lines 51-78: WebSocket endpoint handler
@router.websocket("/ws/conversations/{conversation_id}")
async def conversation_ws(websocket: WebSocket, conversation_id: str):
    # 1. Validate conversation_id is a valid MongoDB ObjectId
    # 2. Load conversation from database
    # 3. Extract agent_key (e.g., "travel", "construction", "general")
    # 4. Load agent document to get systemPrompt
    # 5. Accept WebSocket connection
    # 6. Send "ready" message to frontend
```

**What this does:**
- Validates the conversation exists
- Loads the agent document to get `systemPrompt` (e.g., "You are a helpful travel expert...")
- Loads the agent's `toolsEnabled` array (e.g., `["unit_converter", "calculator", "weather"]`)
- Establishes WebSocket connection
- Sends confirmation to frontend

---

### **Step 4: User Sends a Message**

**File: `backend/app/routes/ws.py`** (lines 80-119)

The frontend sends a JSON message:

```json
{
  "type": "user_message",
  "content": "I want to visit Paris"
}
```

```python
# Lines 80-119: Receive and persist user message
while True:
    data = await websocket.receive_json()  # Line 82: Wait for message
    
    # Validate message type and content (lines 83-91)
    if msg_type != "user_message": ...
    if not content: ...
    
    # Lines 96-108: Save user message to MongoDB
    user_doc = {
        "conversationId": convo_oid,
        "agentKey": agent_key,
        "role": "user",
        "content": content,
        "createdAt": now,
    }
    await db[COL_MESSAGES].insert_one(user_doc)
    
    # Lines 116-119: Broadcast user message to all connected clients
    await manager.broadcast(conversation_id, {
        "type": "message",
        "message": {...user_doc...}
    })
```

**What this does:**
- Receives the user's message
- Saves it to MongoDB `messages` collection
- Updates conversation's `updatedAt` timestamp
- Broadcasts the message to all WebSocket clients (real-time UI update)

---

### **Step 5: Load Conversation History**

**File: `backend/app/routes/ws.py`** (lines 157-172)

Before calling the LLM, we need context (previous messages):

```python
# Lines 157-165: Fetch recent messages for context
cursor = (
    db[COL_MESSAGES]
    .find({"conversationId": convo_oid})
    .sort("createdAt", -1)  # Most recent first
    .limit(20)              # Last 20 messages
)
recent = await cursor.to_list(length=20)
recent.reverse()  # Put oldest first (chronological order)

# Lines 167-172: Convert to chat format
chat_messages = []
for m in recent:
    role = m.get("role")
    if role not in {"user", "assistant"}:
        continue
    chat_messages.append({
        "role": role,      # "user" or "assistant"
        "content": m.get("content")
    })
```

**What this does:**
- Fetches the last 20 messages from this conversation
- Converts them to the format Gemini expects: `[{"role": "user", "content": "..."}, ...]`
- This gives the LLM context about what was said before

---

### **Step 5.5: Run Tools (if enabled) - Level 1 Bonus**

**File: `backend/app/routes/ws.py`** (lines 184-204)

If the agent has `toolsEnabled` configured (loaded from agent document in Step 3), we run them **before** calling the LLM:

```python
# Lines 184-204: Tool execution and broadcasting
async def _emit_tool_message(results):
    tool_text, tool_meta = format_tool_message(results)
    tool_doc = {
        "conversationId": convo_oid,
        "agentKey": agent_key,
        "role": "tool",  # Special role for tool messages
        "content": tool_text,
        "createdAt": _utcnow(),
        "metadata": tool_meta,
    }
    await db[COL_MESSAGES].insert_one(tool_doc)
    await manager.broadcast(conversation_id, {"type": "message", "message": tool_doc})
    return tool_text

# Line 229: Run enabled tools (e.g., unit_converter, calculator, weather)
tool_results = run_enabled_tools(enabled=tools_enabled, user_text=content)

if tool_results:
    tool_text = await _emit_tool_message(tool_results)
    if tool_text:
        # Inject tool results into LLM context
        chat_messages.append({"role": "user", "content": tool_text})
```

**What this does:**
- `toolsEnabled` comes from the agent document (e.g., `["unit_converter", "calculator", "weather"]`)
- Each enabled tool uses regex pattern matching to detect if it should run:
  - `unit_converter`: Matches patterns like "convert 10 ft to m"
  - `calculator`: Matches patterns like "what is 5 + 3" or "calculate 10 * 2"
  - `weather`: Matches patterns like "weather in Paris" or "forecast for New York"
- If a tool matches, it executes and returns a `ToolResult`
- Tool results are persisted as `role: "tool"` messages (visible in the UI)
- Tool output is appended to `chat_messages` as additional "user" context
- The LLM then sees both the original user message AND the tool results

**Example:** User says "convert 10 ft to m" → `unit_converter` tool runs → creates tool message "unit_converter: 10 ft = 3.048 m" → LLM sees this context → LLM can respond with the conversion.

**Example:** User says "weather in Paris" → `weather` tool runs → fetches current weather from Open-Meteo API → creates tool message with temperature, wind, etc. → LLM sees weather data → LLM can incorporate weather into travel advice.

---

### **Step 5.6: Workflow Agent Routing (Level 2 Bonus)**

**File: `backend/app/routes/ws.py`** (lines 206-226)

If the agent is `travel-workflow`, the backend routes to a **LangGraph workflow** instead of a direct LLM call:

```python
# Line 206: Check if this is a workflow agent
is_workflow_agent = agent_key == "travel-workflow"

if is_workflow_agent:
    # Lines 211-216: Run non-weather tools before workflow (if enabled)
    explicit_enabled = [t for t in tools_enabled if t != "weather"]
    explicit_results = run_enabled_tools(enabled=explicit_enabled, user_text=content)
    if explicit_results:
        tool_text = await _emit_tool_message(explicit_results)
        if tool_text:
            chat_messages.append({"role": "user", "content": tool_text})
    
    # Lines 218-225: Run LangGraph workflow
    wf = await run_travel_planner_workflow(
        llm=llm,
        agent_system_prompt=system_prompt,
        messages=chat_messages,
        tools_enabled=tools_enabled,
        user_text=content,
        emit_tool_message=_emit_tool_message,
    )
    reply_text = wf.reply_text
```

**What the travel workflow does:**
1. **Extract constraints**: Uses LLM to extract destination, dates, budget, etc. from user message
2. **Clarify if needed**: If destination is missing, asks a clarifying question (ends workflow early)
3. **Fetch weather** (if `weather` tool is enabled): Calls Open-Meteo API, persists tool message, injects weather into context
4. **Generate plan**: Creates a structured travel plan using all collected information

**Workflow implementation:** `backend/app/services/workflows/travel_planner.py`

---

### **Step 6: Call Gemini LLM (for non-workflow agents)**

**File: `backend/app/routes/ws.py`** (lines 227-239)

For regular agents (not workflow-based), we call the LLM directly:

```python
# Line 182: Get the LLM instance (GeminiLLM or MockLLM)
llm = get_llm()

# Lines 235-239: Generate assistant reply
reply_text = await llm.reply(
    system_prompt=system_prompt,  # Agent's systemPrompt from Step 3
    messages=chat_messages,       # History from Step 5 + tool results from Step 5.5
    max_tokens=int(settings.gemini_max_output_tokens)  # Configurable token limit (default: 4096)
)
```

**What this does:**
- Calls `get_llm()` to get the configured provider (Gemini by default)
- Passes the agent's `systemPrompt` (e.g., "You are a travel expert...")
- Passes conversation history (including tool results if any)
- Passes `max_tokens` to control response length (prevents truncation)
- **This is where the AI magic happens** → see Step 7

---

### **Step 7: Gemini API Call (Inside GeminiLLM)**

**File: `backend/app/services/llm/gemini.py`** (lines 19-109)

This is where we actually call Gemini's API.

Note: We embed the agent system prompt into the first user turn for broad API compatibility (some REST surfaces reject a top-level `systemInstruction` field).

```python
# Lines 36-48: Convert OpenAI-style history into Gemini "contents"
contents: List[Dict[str, Any]] = []
for m in messages:
    role = (m.get("role") or "").strip().lower()
    text = (m.get("content") or "").strip()
    if role == "assistant":
        gemini_role = "model"
    elif role == "user":
        gemini_role = "user"
    else:
        continue
    contents.append({"role": gemini_role, "parts": [{"text": text}]})

# Lines 50-60: Embed system prompt into first user turn
if system_prompt:
    contents = [
        {
            "role": "user",
            "parts": [{"text": f"SYSTEM INSTRUCTIONS (follow exactly):\n{system_prompt.strip()}"}],
        },
        *contents,
    ]

# Lines 62-68: Build API request payload
payload = {
    "contents": contents,
    "generationConfig": {
        "temperature": temperature,
        "maxOutputTokens": max_tokens,
    },
}

# Lines 70-76: Make HTTP POST request to Gemini (v1 API)
endpoint = f"/v1/models/{self.model}:generateContent"
async with httpx.AsyncClient(base_url=self.base_url, timeout=timeout) as client:
    resp = await client.post(endpoint, params={"key": self.api_key}, json=payload)

# Lines 89-109: Extract reply from response
data = resp.json()
candidates = data.get("candidates") or []
candidate = candidates[0]
content = candidate.get("content") or {}
parts = content.get("parts") or []
text = parts[0].get("text") if parts else ""
return (text or "").strip()
```

**What this does:**
- Builds the full message list with system prompt and conversation history
- Sends HTTP POST to `https://generativelanguage.googleapis.com/v1/models/{model}:generateContent`
- Gemini processes the request and generates a reply
- Extracts the text from the response
- Returns the assistant's reply text

**Example API request:**
```json
{
  "contents": [{
    "parts": [{
      "text": "You are a helpful travel expert...\n\nUser: I want to visit Paris\nAssistant: Great! Paris is wonderful...\nUser: What's the best time to go?"
    }]
  }]
}
```

---

### **Step 8: Handle LLM Errors**

**File: `backend/app/routes/ws.py`** (lines 207-218)

If Gemini fails (missing API key, network error, etc.):

```python
# Lines 144-152: Catch exceptions and send error to frontend
except Exception as e:
    await websocket.send_json({
        "type": "error",
        "message": f"LLM unavailable. Check GEMINI_API_KEY / LLM_PROVIDER. Details: {msg}"
    })
    continue  # Don't save assistant message, just show error
```

**What this does:**
- Catches any errors from Gemini (missing key, network failure, etc.)
- Sends an error message to the frontend
- User sees: "LLM unavailable. Check GEMINI_API_KEY..."
- **Does not save** an assistant message (conversation stays clean)

---

### **Step 9: Save Assistant Reply**

**File: `backend/app/routes/ws.py`** (lines 220-232)

If Gemini succeeds, save the reply:

```python
# Lines 154-160: Create assistant message document
assistant_doc = {
    "conversationId": convo_oid,
    "agentKey": agent_key,
    "role": "assistant",
    "content": reply_text,  # From Gemini
    "createdAt": _utcnow(),
}

# Lines 161-166: Save to MongoDB
await db[COL_MESSAGES].insert_one(assistant_doc)

# Lines 168-174: Update conversation timestamp
await db[COL_CONVERSATIONS].update_one(
    {"_id": convo_oid},
    {"$set": {"updatedAt": assistant_doc["createdAt"]}}
)
```

**What this does:**
- Creates a MongoDB document for the assistant's reply
- Saves it to the `messages` collection
- Updates the conversation's `updatedAt` timestamp
- This ensures the conversation is **persisted** (requirement met)

---

### **Step 10: Broadcast Assistant Reply**

**File: `backend/app/routes/ws.py`** (lines 242-245)

Send the reply to all connected WebSocket clients:

```python
# Lines 176-179: Broadcast assistant message
await manager.broadcast(
    conversation_id,
    {
        "type": "message",
        "message": {...assistant_doc...}
    }
)
```

**What this does:**
- Sends the assistant's reply to all WebSocket clients
- Frontend receives it and displays it in the chat UI
- **Real-time update** (requirement met)

---

## Complete Flow Diagram

```
┌─────────────┐
│   Frontend  │
│  (Next.js)  │
└──────┬──────┘
       │ 1. User types "I want to visit Paris"
       │ 2. Send WebSocket: {"type": "user_message", "content": "..."}
       ▼
┌─────────────────────────────────────────────────────────────┐
│  backend/app/routes/ws.py                                   │
│  @router.websocket("/ws/conversations/{conversation_id}")   │
│                                                             │
│  3. Receive message                                         │
│  4. Save user message to MongoDB                            │
│  5. Broadcast user message → Frontend                       │
│                                                             │
│  6. Load last 20 messages from MongoDB                      │
│  7. Load toolsEnabled from agent document                   │
│  8. Run enabled tools (if any match user message)           │
│  9. Check if agent is workflow-based (travel-workflow)      │
│     - If workflow: Run LangGraph workflow                   │
│     - If regular: Call get_llm() → GeminiLLM                │
└──────┬──────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────┐
│  backend/app/services/llm/gemini.py                         │
│  GeminiLLM.reply()                                          │
│                                                             │
│  9. Build message list: [system, ...history, new_user_msg]  │
│  10. POST https://generativelanguage.googleapis.com/...     │
│  11. Gemini generates reply                                 │
│  12. Return reply text                                      │
└──────┬──────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────┐
│  backend/app/routes/ws.py (continued)                       │
│                                                             │
│  13. Save assistant reply to MongoDB                        │
│  14. Broadcast assistant reply → Frontend                   │
└──────┬──────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────┐
│   Frontend                              │
│  (Next.js)                              │
│                                         │
│  15. Display assistant reply in chat UI │
└─────────────────────────────────────────┘
```

---

## Key Files Summary

| File | Purpose | Key Lines |
|------|---------|-----------|
| `backend/app/core/config.py` | Reads env vars (API key, model, etc.) | 13-21 |
| `backend/app/services/llm/__init__.py` | Factory: returns GeminiLLM or MockLLM | 29-50 |
| `backend/app/services/llm/gemini.py` | Makes HTTP call to Gemini API | 19-109 |
| `backend/app/routes/ws.py` | WebSocket handler: receives message, runs tools, routes workflow agents, calls LLM, saves reply | 70-292 |
| `backend/app/services/tools/__init__.py` | Tool registry and runner | 14-88 |
| `backend/app/services/tools/unit_converter.py` | Unit conversion tool | 79-115 |
| `backend/app/services/tools/calculator.py` | Calculator tool | 47-72 |
| `backend/app/services/tools/weather.py` | Weather lookup tool (Open-Meteo API) | 18-107 |
| `backend/app/services/workflows/travel_planner.py` | LangGraph workflow for travel planning agent | 1-247 |

---

## Environment Variables

Set these before running:

```bash
# Required for Gemini
GEMINI_API_KEY=your_gemini_api_key_here

# Optional (defaults shown)
LLM_PROVIDER=gemini                    # or "mock" for fallback
GEMINI_MODEL=gemini-2.5-flash
GEMINI_BASE_URL=https://generativelanguage.googleapis.com
GEMINI_MAX_OUTPUT_TOKENS=4096          # Max tokens in LLM response (increase if seeing truncation)
```

---

## Testing the Flow

1. **Start backend** with `GEMINI_API_KEY` set
2. **Open frontend** → Select an agent → Start a conversation
3. **Type a message** → Watch the WebSocket flow:
   - User message appears immediately (saved + broadcast)
   - Assistant reply appears after Gemini API call completes
4. **Check MongoDB** → Both messages are persisted
5. **Send another message** → Gemini sees the full history (last 20 messages)

---

## Error Handling

- **Missing API key**: Error sent to frontend, no assistant message saved
- **Network failure**: Error sent to frontend, conversation stays clean
- **Invalid conversation ID**: WebSocket closes with error code
- **Database unavailable**: Error sent to frontend, no messages saved

---

## Next Steps

- See `README.md` for setup instructions
- See `Backend.md` for API endpoint details
- See `Documentation.md` for full architecture overview
