from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Set

from bson import ObjectId
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.db.mongo import COL_CONVERSATIONS, COL_MESSAGES, get_db
from app.models.messages import message_doc_to_out
from app.services.llm.mock import MockLLM
from pymongo.errors import PyMongoError


router = APIRouter()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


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
llm = MockLLM()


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

            await manager.broadcast(
                conversation_id,
                {"type": "message", "message": message_doc_to_out(user_doc).model_dump(mode="json")},
            )

            # Generate assistant reply (mock) + persist
            reply_text = llm.reply(agent_key=agent_key, user_text=content)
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

