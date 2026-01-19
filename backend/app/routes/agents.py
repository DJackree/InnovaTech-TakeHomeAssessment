from fastapi import APIRouter

from app.db.mongo import COL_AGENTS, get_db
from app.models.agents import AgentOut, agent_doc_to_out


router = APIRouter()


@router.get("", response_model=list[AgentOut])
async def list_agents() -> list[AgentOut]:
    db = get_db()
    docs = await db[COL_AGENTS].find({}).sort("key", 1).to_list(length=200)
    return [agent_doc_to_out(d) for d in docs]

