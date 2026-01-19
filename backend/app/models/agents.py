from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AgentOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(..., description="MongoDB ObjectId as string")
    key: str
    name: str
    description: str
    color: str
    systemPrompt: str
    toolsEnabled: list[str] = Field(default_factory=list)


def agent_doc_to_out(doc: dict[str, Any]) -> AgentOut:
    return AgentOut(
        id=str(doc.get("_id")),
        key=doc.get("key", ""),
        name=doc.get("name", ""),
        description=doc.get("description", ""),
        color=doc.get("color", ""),
        systemPrompt=doc.get("systemPrompt", ""),
        toolsEnabled=list(doc.get("toolsEnabled") or []),
    )

