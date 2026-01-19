from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.messages import MessageOut


class CreateConversationRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    agentKey: str = Field(..., min_length=1)


class ConversationOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(..., description="MongoDB ObjectId as string")
    agentKey: str
    title: str
    createdAt: datetime
    updatedAt: datetime


class ConversationWithMessagesOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    conversation: ConversationOut
    messages: list[MessageOut]


def conversation_doc_to_out(doc: dict[str, Any]) -> ConversationOut:
    return ConversationOut(
        id=str(doc.get("_id")),
        agentKey=doc.get("agentKey", ""),
        title=doc.get("title", ""),
        createdAt=doc.get("createdAt"),
        updatedAt=doc.get("updatedAt"),
    )

