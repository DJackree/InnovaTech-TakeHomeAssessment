from __future__ import annotations

from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Response

from app.db.mongo import COL_AGENTS, COL_CONVERSATIONS, COL_MESSAGES, get_db
from app.models.conversations import (
    ConversationOut,
    ConversationWithMessagesOut,
    CreateConversationRequest,
    conversation_doc_to_out,
)
from app.models.messages import MessageOut, message_doc_to_out


router = APIRouter()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _parse_object_id(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return ObjectId(value)


@router.post("", response_model=ConversationOut)
async def create_conversation(body: CreateConversationRequest) -> ConversationOut:
    db = get_db()

    agent = await db[COL_AGENTS].find_one({"key": body.agentKey})
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    now = _utcnow()
    agent_name = (agent.get("name") or body.agentKey).strip()
    default_title = f"New {agent_name} chat"
    doc = {
        "agentKey": body.agentKey,
        "title": default_title,
        "createdAt": now,
        "updatedAt": now,
    }
    res = await db[COL_CONVERSATIONS].insert_one(doc)
    doc["_id"] = res.inserted_id
    return conversation_doc_to_out(doc)


@router.get("", response_model=list[ConversationOut])
async def list_conversations(limit: int = 50) -> list[ConversationOut]:
    db = get_db()

    capped = max(1, min(limit, 200))
    docs = (
        await db[COL_CONVERSATIONS]
        .find({})
        .sort("updatedAt", -1)
        .limit(capped)
        .to_list(length=capped)
    )
    return [conversation_doc_to_out(d) for d in docs]


@router.get("/{conversation_id}", response_model=ConversationWithMessagesOut)
async def get_conversation(conversation_id: str) -> ConversationWithMessagesOut:
    db = get_db()

    oid = _parse_object_id(conversation_id)
    convo = await db[COL_CONVERSATIONS].find_one({"_id": oid})
    if convo is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    message_docs = (
        await db[COL_MESSAGES]
        .find({"conversationId": oid})
        .sort("createdAt", 1)
        .to_list(length=500)
    )
    messages: list[MessageOut] = [message_doc_to_out(d) for d in message_docs]

    return ConversationWithMessagesOut(
        conversation=conversation_doc_to_out(convo),
        messages=messages,
    )


@router.delete("/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: str) -> Response:
    """
    Delete a conversation and all related messages.
    """
    db = get_db()

    oid = _parse_object_id(conversation_id)
    convo = await db[COL_CONVERSATIONS].find_one({"_id": oid})
    if convo is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Delete messages first, then conversation.
    await db[COL_MESSAGES].delete_many({"conversationId": oid})
    await db[COL_CONVERSATIONS].delete_one({"_id": oid})
    return Response(status_code=204)

