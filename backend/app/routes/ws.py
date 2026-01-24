from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Set

from bson import ObjectId
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.config import settings

from app.db.mongo import COL_AGENTS, COL_CONVERSATIONS, COL_MESSAGES, get_db
from app.models.messages import message_doc_to_out
from app.services.llm import get_llm
from app.services.tools import format_tool_message, run_enabled_tools
from app.services.workflows.travel_planner import run_travel_planner_workflow
from pymongo.errors import PyMongoError


router = APIRouter()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _make_title_from_first_message(content: str) -> str:
    """
    Create a short, readable conversation title from the first user message.
    """
    compact = " ".join((content or "").split())
    if not compact:
        return ""
    # Keep titles short and readable in the UI.
    max_len = 60
    if len(compact) <= max_len:
        return compact
    return compact[: max_len - 1].rstrip() + "…"


class ConnectionManager:
    def __init__(self) -> None:
        self._conversations: Dict[str, Set[WebSocket]] = {}

    async def connect(self, conversation_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._conversations.setdefault(conversation_id, set()).add(websocket)

    def disconnect(self, conversation_id: str, websocket: WebSocket) -> None:
        sockets = self._conversations.get(conversation_id)
        if not sockets:
            return
        sockets.discard(websocket)
        if not sockets:
            self._conversations.pop(conversation_id, None)

    async def broadcast(self, conversation_id: str, payload: dict[str, Any]) -> None:
        sockets = list(self._conversations.get(conversation_id, set()))
        for ws in sockets:
            try:
                await ws.send_json(payload)
            except Exception:
                # best-effort: drop broken sockets
                self.disconnect(conversation_id, ws)


manager = ConnectionManager()


@router.websocket("/ws/conversations/{conversation_id}")
async def conversation_ws(websocket: WebSocket, conversation_id: str) -> None:
    db = get_db()

    if not ObjectId.is_valid(conversation_id):
        await websocket.close(code=1008)
        return

    convo_oid = ObjectId(conversation_id)
    try:
        convo = await db[COL_CONVERSATIONS].find_one({"_id": convo_oid})
    except PyMongoError:
        await websocket.close(code=1013)
        return
    if convo is None:
        await websocket.close(code=1008)
        return

    agent_key = convo.get("agentKey", "general")
    initial_title = (convo.get("title") or "").strip()
    try:
        agent = await db[COL_AGENTS].find_one({"key": agent_key})
    except PyMongoError:
        await websocket.close(code=1013)
        return
    system_prompt = (agent or {}).get("systemPrompt")
    tools_enabled = list((agent or {}).get("toolsEnabled") or [])

    await manager.connect(conversation_id, websocket)
    await websocket.send_json({"type": "ready", "conversationId": conversation_id, "agentKey": agent_key})

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            if msg_type != "user_message":
                await websocket.send_json({"type": "error", "message": "Unsupported message type"})
                continue

            content = (data.get("content") or "").strip()
            if not content:
                await websocket.send_json({"type": "error", "message": "Message content is required"})
                continue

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
                user_res = await db[COL_MESSAGES].insert_one(user_doc)
            except PyMongoError:
                await websocket.send_json({"type": "error", "message": "Database unavailable"})
                continue
            user_doc["_id"] = user_res.inserted_id

            try:
                await db[COL_CONVERSATIONS].update_one({"_id": convo_oid}, {"$set": {"updatedAt": now}})
            except PyMongoError:
                await websocket.send_json({"type": "error", "message": "Database unavailable"})
                continue

            # If this is a brand-new conversation, upgrade the default title to a snippet of the first message.
            # We only do this when the title is blank or still the default "New ..." title.
            if not initial_title or initial_title.lower().startswith("new "):
                new_title = _make_title_from_first_message(content)
                if new_title:
                    try:
                        res = await db[COL_CONVERSATIONS].update_one(
                            {"_id": convo_oid, "title": convo.get("title", "")},
                            {"$set": {"title": new_title}},
                        )
                        if res.modified_count:
                            convo["title"] = new_title
                            initial_title = new_title
                    except PyMongoError:
                        # Title update is non-critical; ignore failures.
                        pass

            await manager.broadcast(
                conversation_id,
                {"type": "message", "message": message_doc_to_out(user_doc).model_dump(mode="json")},
            )

            # Generate assistant reply (LLM) + persist
            try:
                # Pull a small window of history for context (most recent N).
                cursor = (
                    db[COL_MESSAGES]
                    .find({"conversationId": convo_oid}, projection={"role": 1, "content": 1, "createdAt": 1})
                    .sort("createdAt", -1)
                    .limit(20)
                )
                recent = await cursor.to_list(length=20)
                recent.reverse()

                chat_messages = []
                for m in recent:
                    role = m.get("role")
                    if role not in {"user", "assistant"}:
                        continue
                    chat_messages.append({"role": role, "content": (m.get("content") or "")})

                # (tool messages are persisted but treated as user context for the LLM)
                # We'll append tool output as a synthetic user message later in the flow.

                # Tool messages are persisted as role="tool" but treated as additional user context for the LLM.

                llm = get_llm()

                async def _emit_tool_message(results):
                    tool_text, tool_meta = format_tool_message(results)
                    tool_doc = {
                        "conversationId": convo_oid,
                        "agentKey": agent_key,
                        "role": "tool",
                        "content": tool_text,
                        "createdAt": _utcnow(),
                        "metadata": tool_meta,
                    }
                    try:
                        tool_res = await db[COL_MESSAGES].insert_one(tool_doc)
                        tool_doc["_id"] = tool_res.inserted_id
                        await manager.broadcast(
                            conversation_id,
                            {"type": "message", "message": message_doc_to_out(tool_doc).model_dump(mode="json")},
                        )
                    except PyMongoError:
                        await websocket.send_json({"type": "error", "message": "Database unavailable"})
                        return ""
                    return tool_text

                is_workflow_agent = agent_key == "travel-workflow"

                if is_workflow_agent:
                    # If the workflow agent has other tools enabled, still run explicit non-weather tools
                    # based on the user message before the workflow executes.
                    explicit_enabled = [t for t in tools_enabled if (t or "").strip() != "weather"]
                    explicit_results = run_enabled_tools(enabled=explicit_enabled, user_text=content)
                    if explicit_results:
                        tool_text = await _emit_tool_message(explicit_results)
                        if tool_text:
                            chat_messages.append({"role": "user", "content": tool_text})

                    wf = await run_travel_planner_workflow(
                        llm=llm,
                        agent_system_prompt=system_prompt,
                        messages=chat_messages,
                        tools_enabled=tools_enabled,
                        user_text=content,
                        emit_tool_message=_emit_tool_message,
                    )
                    reply_text = wf.reply_text
                else:
                    # Run tools for the current user message (deterministic, no external API keys).
                    tool_results = run_enabled_tools(enabled=tools_enabled, user_text=content)
                    if tool_results:
                        tool_text = await _emit_tool_message(tool_results)
                        if tool_text:
                            chat_messages.append({"role": "user", "content": tool_text})

                    reply_text = await llm.reply(
                        system_prompt=system_prompt,
                        messages=chat_messages,
                        max_tokens=int(settings.gemini_max_output_tokens),
                    )

                if not reply_text:
                    reply_text = "I couldn't generate a response. Please try again."
            except Exception as e:
                msg = str(e) or e.__class__.__name__
                await websocket.send_json(
                    {
                        "type": "error",
                        "message": (
                            "LLM unavailable. Check LLM_PROVIDER and GEMINI_API_KEY. "
                            f"Details: {msg}"
                        ),
                    }
                )
                continue

            assistant_doc = {
                "conversationId": convo_oid,
                "agentKey": agent_key,
                "role": "assistant",
                "content": reply_text,
                "createdAt": _utcnow(),
            }
            try:
                assistant_res = await db[COL_MESSAGES].insert_one(assistant_doc)
            except PyMongoError:
                await websocket.send_json({"type": "error", "message": "Database unavailable"})
                continue
            assistant_doc["_id"] = assistant_res.inserted_id

            try:
                await db[COL_CONVERSATIONS].update_one(
                    {"_id": convo_oid}, {"$set": {"updatedAt": assistant_doc["createdAt"]}}
                )
            except PyMongoError:
                await websocket.send_json({"type": "error", "message": "Database unavailable"})
                continue

            await manager.broadcast(
                conversation_id,
                {"type": "message", "message": message_doc_to_out(assistant_doc).model_dump(mode="json")},
            )

    except WebSocketDisconnect:
        manager.disconnect(conversation_id, websocket)
    except Exception:
        manager.disconnect(conversation_id, websocket)
        try:
            await websocket.close(code=1011)
        except Exception:
            pass

