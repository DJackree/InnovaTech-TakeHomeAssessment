# Redux Data Flow Scenarios - Personal Learning Guide

> **⚠️ This document is for personal learning and understanding of Redux.**
> 
> **First-time Redux user guide** - Explaining how data flows through Redux in this project.

This document explains the complete data flow from user actions to database updates and back to the UI. It covers how Redux syncs data, how pages pull from Redux, and the full workflow with code examples.

---

## Key Concepts First

### How Redux Syncs Data

**Answer: Pages pull from Redux, Redux pulls from the backend**

Redux does NOT push to the database. Here's the flow:

1. **User Action** → Component dispatches action
2. **Redux makes API call** → Backend updates database
3. **Backend returns data** → Redux updates state
4. **Component re-renders** → UI shows new data

### Important Points

- **Redux is a cache**, not the source of truth. The database is the source of truth.
- **Components read from Redux**, not directly from the database.
- **Updates flow**: Component → Redux action → Backend API → Database → Backend response → Redux state → Component re-renders
- **WebSocket messages** update Redux, which triggers UI updates automatically.

---

## Scenario 1: Loading Agents (REST API → Redux → UI)

This is the simplest flow: fetching data from the backend and displaying it.

### Step 1: Component Dispatches Action

**File:** `frontend/src/app/page.tsx` (line 22)

```typescript
useEffect(() => {
  dispatch(fetchAgents());  // ← Triggers the action
  dispatch(fetchConversations());
}, [dispatch]);
```

**What happens:**
- When the Home page loads, it dispatches `fetchAgents()`
- This tells Redux: "Go get the agents list"

### Step 2: Redux Async Thunk Makes API Call

**File:** `frontend/src/store/slices/agentsSlice.ts` (lines 25-28)

```typescript
export const fetchAgents = createAsyncThunk("agents/fetchAgents", async () => {
  const res = await api.get<Agent[]>("/agents");  // ← HTTP GET request
  return res.data;  // ← Returns the data
});
```

**What happens:**
- Redux automatically sets `status = "loading"` (handled in lines 36-38)
- Makes HTTP GET request to `http://127.0.0.1:8000/agents`
- Waits for the response

### Step 3: Backend Handles Request

**File:** `backend/app/routes/agents.py` (lines 10-14)

```python
@router.get("", response_model=list[AgentOut])
async def list_agents() -> list[AgentOut]:
    db = get_db()
    docs = await db[COL_AGENTS].find({}).sort("key", 1).to_list(length=200)
    return [agent_doc_to_out(d) for d in docs]
```

**What happens:**
- FastAPI receives GET request to `/agents`
- Queries MongoDB: `db.agents.find({})`
- Returns JSON array of agents like:
  ```json
  [
    { "id": "1", "key": "travel", "name": "Travel", ... },
    { "id": "2", "key": "construction", "name": "Construction", ... }
  ]
  ```

### Step 4: Redux Updates State

**File:** `frontend/src/store/slices/agentsSlice.ts` (lines 40-42)

```typescript
.addCase(fetchAgents.fulfilled, (state, action) => {
  state.status = "succeeded";
  state.agents = action.payload;  // ← Stores agents in Redux
})
```

**Redux state now looks like:**
```typescript
{
  agents: {
    agents: [
      { id: "1", name: "Travel", key: "travel", ... },
      { id: "2", name: "Construction", key: "construction", ... }
    ],
    status: "succeeded",
    error: undefined
  }
}
```

### Step 5: Component Pulls from Redux and Re-renders

**File:** `frontend/src/app/page.tsx` (lines 14-15, 85-89)

```typescript
// Component reads from Redux
const agentsState = useAppSelector((s) => s.agents);  // ← Reads from Redux
const { agents } = agentsState;

// Later in JSX
{agents.map((a) => (
  <option key={a.key} value={a.key}>
    {a.name}  // ← Displays agent name
  </option>
))}
```

**What happens:**
- `useAppSelector` subscribes to Redux state
- When state changes, React automatically re-renders the component
- UI now shows the agents in the dropdown

---

## Scenario 2: Creating a Conversation (REST API → Database → Redux → UI)

This shows how user actions create new data and update the UI.

### Step 1: User Clicks "Start" Button

**File:** `frontend/src/app/page.tsx` (lines 94-99)

```typescript
onClick={async () => {
  if (!selectedAgent) return;
  const res = await dispatch(createConversation(selectedAgent));  // ← Dispatch action
  if (createConversation.fulfilled.match(res)) {
    window.location.href = `/chat/${res.payload.id}`;  // ← Navigate to chat
  }
}}
```

**What happens:**
- User selects an agent and clicks "Start"
- Component dispatches `createConversation(selectedAgent)`
- Waits for the action to complete

### Step 2: Redux Makes POST Request

**File:** `frontend/src/store/slices/conversationsSlice.ts` (lines 31-36)

```typescript
export const createConversation = createAsyncThunk(
  "conversations/createConversation",
  async (agentKey: string) => {
    const res = await api.post<Conversation>("/conversations", { agentKey });  // ← POST request
    return res.data;  // ← Returns new conversation
  }
);
```

**What happens:**
- Redux makes HTTP POST to `/conversations` with `{ agentKey: "travel" }`
- Backend will create a new conversation

### Step 3: Backend Creates Conversation in Database

**File:** `backend/app/routes/conversations.py` (lines 31-48)

```python
@router.post("", response_model=ConversationOut)
async def create_conversation(body: CreateConversationRequest) -> ConversationOut:
    db = get_db()
    
    agent = await db[COL_AGENTS].find_one({"key": body.agentKey})
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    now = _utcnow()
    doc = {
        "agentKey": body.agentKey,
        "title": "",
        "createdAt": now,
        "updatedAt": now,
    }
    res = await db[COL_CONVERSATIONS].insert_one(doc)  # ← SAVES TO MONGODB
    doc["_id"] = res.inserted_id
    return conversation_doc_to_out(doc)  # ← Returns to frontend
```

**What happens:**
- Backend validates that the agent exists
- Creates a new document with `createdAt` and `updatedAt` timestamps
- **Inserts into MongoDB** `conversations` collection
- Returns the new conversation object with an ID

### Step 4: Redux Updates State

**File:** `frontend/src/store/slices/conversationsSlice.ts` (lines 57-59)

```typescript
.addCase(createConversation.fulfilled, (state, action) => {
  state.conversations = [action.payload, ...state.conversations];  // ← Adds to list
})
```

**Redux state now looks like:**
```typescript
{
  conversations: {
    conversations: [
      { id: "new-id", agentKey: "travel", title: "", ... },  // ← New conversation at front
      { id: "old-id", agentKey: "construction", ... }
    ],
    status: "succeeded"
  }
}
```

### Step 5: UI Updates Automatically

The home page automatically re-renders and shows the new conversation in the list (the component reads from `useAppSelector`, so it updates when Redux state changes).

---

## Scenario 3: Sending a Message (WebSocket → Database → Redux → UI)

This is the most complex flow because it uses WebSocket for real-time communication.

### Step 1: User Types and Sends Message

**File:** `frontend/src/app/chat/[conversationId]/page.tsx` (lines 151-161)

```typescript
onSubmit={(e) => {
  e.preventDefault();
  const content = text.trim();
  if (!content) return;
  const ws = wsRef.current;
  if (!ws || ws.readyState !== WebSocket.OPEN) return;
  ws.send(JSON.stringify({ type: "user_message", content }));  // ← Sends via WebSocket
  setText("");  // ← Clears input
}}
```

**What happens:**
- User types a message and hits Enter
- Component sends message directly via WebSocket (NOT through Redux)
- Input field is cleared

**Note:** This does NOT go through Redux. It sends directly via WebSocket.

### Step 2: Backend Receives WebSocket Message

**File:** `backend/app/routes/ws.py` (lines 81-88)

```python
while True:
    data = await websocket.receive_json()  # ← Receives message
    msg_type = data.get("type")
    if msg_type != "user_message":
        await websocket.send_json({"type": "error", "message": "Unsupported message type"})
        continue
    
    content = (data.get("content") or "").strip()
```

**What happens:**
- Backend WebSocket handler receives the message
- Validates the message type
- Extracts the content

### Step 3: Backend Saves User Message to Database

**File:** `backend/app/routes/ws.py` (lines 93-108)

```python
now = _utcnow()

# Persist user message
user_doc = {
    "conversationId": convo_oid,
    "agentKey": agent_key,
    "role": "user",
    "content": content,
    "createdAt": now,
}
try:
    user_res = await db[COL_MESSAGES].insert_one(user_doc)  # ← SAVES TO MONGODB
except PyMongoError:
    await websocket.send_json({"type": "error", "message": "Database unavailable"})
    continue
user_doc["_id"] = user_res.inserted_id
```

**What happens:**
- Creates a message document
- **Saves to MongoDB** `messages` collection
- Gets the generated ID

### Step 4: Backend Broadcasts User Message Back

**File:** `backend/app/routes/ws.py` (lines 116-119)

```python
await manager.broadcast(
    conversation_id,
    {"type": "message", "message": message_doc_to_out(user_doc).model_dump(mode="json")},
)
```

**What happens:**
- Backend sends the saved message back to all connected WebSocket clients
- This ensures the frontend receives the message with the database ID

### Step 5: Frontend Receives Message and Updates Redux

**File:** `frontend/src/ws/chatSocket.ts` (lines 22-31)

```typescript
ws.onmessage = (ev) => {
  try {
    const data = JSON.parse(ev.data) as ServerEvent;
    if (data.type === "message") {
      dispatch(upsertMessage(data.message));  // ← Updates Redux!
    }
  } catch {
    // ignore
  }
};
```

**What happens:**
- WebSocket receives the message from backend
- Calls `dispatch(upsertMessage(data.message))`
- This updates Redux state

### Step 6: Redux Updates State

**File:** `frontend/src/store/slices/messagesSlice.ts` (lines 55-59)

```typescript
upsertMessage(state, action: PayloadAction<Message>) {
  const msg = action.payload;
  const list = state.messagesByConversationId[msg.conversationId] || [];
  if (list.some((m) => m.id === msg.id)) return;  // ← Prevents duplicates
  state.messagesByConversationId[msg.conversationId] = [...list, msg];  // ← Adds message
}
```

**What happens:**
- Redux adds the message to the conversation's message list
- Prevents duplicate messages (checks if message ID already exists)

### Step 7: Component Re-renders with New Message

**File:** `frontend/src/app/chat/[conversationId]/page.tsx` (lines 19-21, 113-132)

```typescript
// Component reads messages from Redux
const messages = useAppSelector(
  (s) => s.messages.messagesByConversationId[conversationId] || []
);

// Later in JSX
{messages.map((m) => (
  <div key={m.id}>
    <div>{m.content}</div>  // ← Displays message
  </div>
))}
```

**What happens:**
- `useAppSelector` detects state change
- Component automatically re-renders
- User message appears in the chat UI

### Step 8: Backend Generates LLM Response

**File:** `backend/app/routes/ws.py` (lines 140-141)

```python
llm = get_llm()
reply_text = await llm.reply(system_prompt=system_prompt, messages=chat_messages)
```

**What happens:**
- Backend calls the LLM (Gemini) with the conversation history
- LLM generates a response

### Step 9: Backend Saves Assistant Message to Database

**File:** `backend/app/routes/ws.py` (lines 157-169)

```python
assistant_doc = {
    "conversationId": convo_oid,
    "agentKey": agent_key,
    "role": "assistant",
    "content": reply_text,
    "createdAt": _utcnow(),
}
try:
    assistant_res = await db[COL_MESSAGES].insert_one(assistant_doc)  # ← SAVES TO MONGODB
except PyMongoError:
    await websocket.send_json({"type": "error", "message": "Database unavailable"})
    continue
assistant_doc["_id"] = assistant_res.inserted_id
```

**What happens:**
- Creates assistant message document
- **Saves to MongoDB** `messages` collection
- Gets the generated ID

### Step 10: Backend Broadcasts Assistant Message

**File:** `backend/app/routes/ws.py` (lines 179-182)

```python
await manager.broadcast(
    conversation_id,
    {"type": "message", "message": message_doc_to_out(assistant_doc).model_dump(mode="json")},
)
```

**What happens:**
- Backend sends the assistant message to all connected clients

### Step 11: Frontend Receives and Updates Redux (Same as Step 5-7)

The assistant message goes through the same flow:
- WebSocket receives message
- `dispatch(upsertMessage())` updates Redux
- Component re-renders
- Assistant message appears in UI

---

## Visual Flow Diagrams

### REST API Flow (Agents, Conversations)

```
┌─────────────┐
│   User      │
│  (Browser)  │
└──────┬──────┘
       │ 1. Clicks "Start"
       ▼
┌─────────────────────────────────┐
│  Component (page.tsx)           │
│  dispatch(createConversation()) │
└──────┬──────────────────────────┘
       │ 2. Dispatches action
       ▼
┌─────────────────────────────────┐
│  Redux (createAsyncThunk)       │
│  api.post("/conversations")     │
└──────┬──────────────────────────┘
       │ 3. HTTP POST request
       ▼
┌─────────────────────────────────┐
│  Backend (FastAPI)              │
│  POST /conversations            │
└──────┬──────────────────────────┘
       │ 4. Validates & processes
       ▼
┌─────────────────────────────────┐
│  MongoDB                        │
│  db.conversations.insert_one()  │
└──────┬──────────────────────────┘
       │ 5. Saves to database
       │
       │ 6. Returns new conversation
       ▼
┌─────────────────────────────────┐
│  Backend                        │
│  Returns JSON response          │
└──────┬──────────────────────────┘
       │ 7. HTTP response
       ▼
┌─────────────────────────────────┐
│  Redux (reducer)                │
│  state.conversations = [...new] │
└──────┬──────────────────────────┘
       │ 8. Updates state
       ▼
┌─────────────────────────────────┐
│  Component (useAppSelector)     │
│  Automatically re-renders       │
└──────┬──────────────────────────┘
       │ 9. UI updates
       ▼
┌─────────────┐
│   User      │
│  Sees new   │
│  conversation│
└─────────────┘
```

### WebSocket Flow (Messages)

```
┌─────────────┐
│   User      │
│  Types msg  │
└──────┬──────┘
       │ 1. Submits form
       ▼
┌───────────────────────────────────┐
│  Component                        │
│  ws.send({ type: "user_message" })│
└──────┬────────────────────────────┘
       │ 2. WebSocket send
       ▼
┌─────────────────────────────────┐
│  Backend (WebSocket)            │
│  Receives message               │
└──────┬──────────────────────────┘
       │ 3. Processes
       ▼
┌─────────────────────────────────┐
│  MongoDB                        │
│  Saves user message             │
└──────┬──────────────────────────┘
       │ 4. Database updated
       │
       │ 5. Broadcasts back
       ▼
┌─────────────────────────────────┐
│  WebSocket (broadcast)          │
│  Sends to all connected clients │
└──────┬──────────────────────────┘
       │ 6. WebSocket message
       ▼
┌─────────────────────────────────┐
│  Frontend (chatSocket.ts)       │
│  dispatch(upsertMessage())      │
└──────┬──────────────────────────┘
       │ 7. Updates Redux
       ▼
┌─────────────────────────────────┐
│  Component                      │
│  useAppSelector → re-renders    │
└──────┬──────────────────────────┘
       │ 8. UI shows message
       ▼
┌─────────────┐
│   User      │
│  Sees msg   │
└─────────────┘
```

---

## Summary: How Data Flows

### REST API Pattern (Agents, Conversations)

1. **Component** dispatches action (`dispatch(fetchAgents())`)
2. **Redux** makes HTTP request (`api.get("/agents")`)
3. **Backend** queries database (`db.agents.find()`)
4. **Backend** returns JSON response
5. **Redux** updates state (reducer handles `fulfilled` case)
6. **Component** re-renders (because `useAppSelector` detected change)
7. **UI** displays new data

### WebSocket Pattern (Messages)

1. **User** sends message via WebSocket (`ws.send()`)
2. **Backend** receives message
3. **Backend** saves to database (`db.messages.insert_one()`)
4. **Backend** broadcasts back via WebSocket
5. **Frontend** receives message (`ws.onmessage`)
6. **Frontend** updates Redux (`dispatch(upsertMessage())`)
7. **Component** re-renders (because `useAppSelector` detected change)
8. **UI** shows new message

---

## Key Takeaways

1. **Redux is a cache** - It stores data in memory, but the database is the source of truth
2. **Components read from Redux** - They use `useAppSelector` to get data
3. **Updates flow through backend** - Component → Redux → Backend API → Database → Backend → Redux → Component
4. **WebSocket is different** - Messages go directly via WebSocket, then Redux updates when received
5. **Automatic re-renders** - When Redux state changes, components using that state automatically re-render

---

## Questions Answered

### Q: Do pages pull data from Redux?
**A:** Yes! Pages use `useAppSelector` to read from Redux state. When state changes, components automatically re-render.

### Q: When data is updated, is it pushed to Redux then Redux updates the database?
**A:** No! The flow is:
- User action → Component dispatches action
- Redux makes API call → Backend updates database
- Backend returns data → Redux updates state
- Component re-renders

Redux does NOT directly update the database. The backend handles all database operations.

### Q: How does Redux sync data?
**A:** 
- **REST API**: Component dispatches → Redux calls API → Backend queries DB → Returns data → Redux updates state → Component re-renders
- **WebSocket**: User sends message → WebSocket → Backend saves to DB → Backend broadcasts → Frontend receives → Redux updates → Component re-renders

---

**Remember:** Redux is just a state management tool. It doesn't talk to the database directly. The backend is the bridge between Redux and the database!
