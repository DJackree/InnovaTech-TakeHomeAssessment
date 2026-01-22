from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


MessageRole = Literal["user", "assistant", "system", "tool"]


class MessageOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(..., description="MongoDB ObjectId as string")
    conversationId: str = Field(..., description="MongoDB ObjectId as string")
    agentKey: str
    role: MessageRole
    content: str
    createdAt: datetime
    metadata: Optional[dict[str, Any]] = None


def message_doc_to_out(doc: dict[str, Any]) -> MessageOut:
    return MessageOut(
        id=str(doc.get("_id")),
        conversationId=str(doc.get("conversationId")),
        agentKey=doc.get("agentKey", ""),
        role=doc.get("role", "assistant"),
        content=doc.get("content", ""),
        createdAt=doc.get("createdAt"),
        metadata=doc.get("metadata"),
    )

