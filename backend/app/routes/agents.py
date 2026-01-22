from __future__ import annotations

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Response

try:
    from pymongo.errors import DuplicateKeyError
except Exception:  # pragma: no cover
    DuplicateKeyError = Exception  # type: ignore

from app.db.mongo import COL_AGENTS, COL_CONVERSATIONS, get_db
from app.models.agents import AgentCreate, AgentOut, AgentUpdate, agent_doc_to_out


router = APIRouter()


def _parse_object_id(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise HTTPException(status_code=404, detail="Agent not found")
    return ObjectId(value)


@router.get("", response_model=list[AgentOut])
async def list_agents() -> list[AgentOut]:
    db = get_db()
    docs = await db[COL_AGENTS].find({}).sort("key", 1).to_list(length=200)
    return [agent_doc_to_out(d) for d in docs]


@router.get("/{agent_id}", response_model=AgentOut)
async def get_agent(agent_id: str) -> AgentOut:
    db = get_db()
    oid = _parse_object_id(agent_id)
    doc = await db[COL_AGENTS].find_one({"_id": oid})
    if doc is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent_doc_to_out(doc)


@router.post("", response_model=AgentOut, status_code=201)
async def create_agent(body: AgentCreate) -> AgentOut:
    db = get_db()

    existing = await db[COL_AGENTS].find_one({"key": body.key})
    if existing is not None:
        raise HTTPException(status_code=409, detail="Agent key already exists")

    doc = body.model_dump()
    try:
        res = await db[COL_AGENTS].insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Agent key already exists")

    doc["_id"] = res.inserted_id
    return agent_doc_to_out(doc)


@router.put("/{agent_id}", response_model=AgentOut)
async def update_agent(agent_id: str, body: AgentUpdate) -> AgentOut:
    db = get_db()
    oid = _parse_object_id(agent_id)

    existing = await db[COL_AGENTS].find_one({"_id": oid})
    if existing is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    patch = {k: v for k, v in body.model_dump().items() if v is not None}
    if not patch:
        return agent_doc_to_out(existing)

    await db[COL_AGENTS].update_one({"_id": oid}, {"$set": patch})
    updated = await db[COL_AGENTS].find_one({"_id": oid})
    if updated is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent_doc_to_out(updated)


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(agent_id: str) -> Response:
    """
    Delete an agent.

    Safety: do not delete if any conversations still reference this agent key.
    """
    db = get_db()
    oid = _parse_object_id(agent_id)

    agent = await db[COL_AGENTS].find_one({"_id": oid})
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    agent_key = agent.get("key")
    if agent_key:
        in_use = await db[COL_CONVERSATIONS].count_documents({"agentKey": agent_key}, limit=1)
        if in_use:
            raise HTTPException(
                status_code=409,
                detail="Agent is in use by existing conversations and cannot be deleted",
            )

    await db[COL_AGENTS].delete_one({"_id": oid})
    return Response(status_code=204)

