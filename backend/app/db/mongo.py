from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import settings


COL_AGENTS = "agents"
COL_CONVERSATIONS = "conversations"
COL_MESSAGES = "messages"


@dataclass
class MongoState:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


mongo_state = MongoState()


def connect_mongo() -> None:
    """
    Create the Mongo client and database handle.
    Call during FastAPI startup.
    """
    if mongo_state.client is not None and mongo_state.db is not None:
        return

    client = AsyncIOMotorClient(
        settings.mongo_uri,
        serverSelectionTimeoutMS=int(settings.mongo_server_selection_timeout_ms),
        connectTimeoutMS=int(settings.mongo_connect_timeout_ms),
        socketTimeoutMS=int(settings.mongo_socket_timeout_ms),
    )
    db = client[settings.mongo_db_name]
    mongo_state.client = client
    mongo_state.db = db


async def disconnect_mongo() -> None:
    """
    Close Mongo client.
    Call during FastAPI shutdown.
    """
    if mongo_state.client is not None:
        mongo_state.client.close()
    mongo_state.client = None
    mongo_state.db = None


def get_db() -> AsyncIOMotorDatabase:
    if mongo_state.db is None:
        raise RuntimeError("MongoDB is not initialized. Did startup run connect_mongo()?")
    return mongo_state.db


async def ping_mongo() -> bool:
    if mongo_state.client is None:
        return False
    try:
        res = await mongo_state.client.admin.command("ping")
        return bool(res.get("ok"))
    except Exception:
        return False


async def init_indexes_and_seed() -> None:
    """
    Create indexes and seed default agents.
    Safe to call multiple times.
    """
    db = get_db()

    # Indexes
    await db[COL_AGENTS].create_index("key", unique=True)
    await db[COL_CONVERSATIONS].create_index("updatedAt")
    await db[COL_MESSAGES].create_index([("conversationId", 1), ("createdAt", 1)])

    # Seed agents (upsert so reruns are safe)
    default_agents = [
        {
            "key": "travel",
            "name": "Travel",
            "description": "Helps plan trips, itineraries, and travel logistics.",
            "color": "#2563EB",
            "systemPrompt": "You are a helpful travel expert. Ask clarifying questions and provide practical, structured plans.",
            "toolsEnabled": [],
        },
        {
            "key": "travel-workflow",
            "name": "Travel (Workflow)",
            "description": "Workflow-based travel planner (LangGraph) that collects constraints and validates with tools.",
            "color": "#7C3AED",
            "systemPrompt": "You are a helpful travel expert. Ask clarifying questions when needed and provide practical, structured plans.",
            # Level 2 bonus: workflow agent using LangGraph with optional tool validation.
            "toolsEnabled": ["weather"],
        },
        {
            "key": "construction",
            "name": "Construction",
            "description": "Helps with construction planning, materials, and basic estimating.",
            "color": "#B45309",
            "systemPrompt": "You are a practical construction expert. Be safety-conscious and explain assumptions clearly.",
            # Level 1 bonus: enable offline tools for this agent.
            "toolsEnabled": ["unit_converter", "calculator"],
        },
        {
            "key": "general",
            "name": "General",
            "description": "General purpose assistant for anything else.",
            "color": "#16A34A",
            "systemPrompt": "You are a helpful general assistant. Be concise and accurate.",
            "toolsEnabled": [],
        },
    ]

    for agent in default_agents:
        await db[COL_AGENTS].update_one(
            {"key": agent["key"]},
            {"$setOnInsert": agent},
            upsert=True,
        )

