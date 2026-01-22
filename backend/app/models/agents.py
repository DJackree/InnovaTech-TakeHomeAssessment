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


class AgentCreate(BaseModel):
    """
    Create a new agent.

    Note: `key` is treated as a stable identifier referenced by conversations.
    """

    model_config = ConfigDict(extra="forbid")

    key: str = Field(
        ...,
        min_length=1,
        max_length=40,
        pattern=r"^[a-z0-9_-]+$",
        description="Stable agent key (lowercase letters, digits, _ or -).",
    )
    name: str = Field(..., min_length=1, max_length=80)
    description: str = Field(..., min_length=1, max_length=280)
    color: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$", description="Hex color like #2563EB")
    systemPrompt: str = Field(..., min_length=1, max_length=6000)
    toolsEnabled: list[str] = Field(default_factory=list)


class AgentUpdate(BaseModel):
    """
    Update an existing agent.

    `key` is intentionally not editable here to avoid breaking existing conversations.
    """

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, min_length=1, max_length=280)
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    systemPrompt: str | None = Field(default=None, min_length=1, max_length=6000)
    toolsEnabled: list[str] | None = None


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

