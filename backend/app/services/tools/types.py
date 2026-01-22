from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ToolResult:
    tool: str
    used: bool
    summary: str
    data: dict[str, Any]

