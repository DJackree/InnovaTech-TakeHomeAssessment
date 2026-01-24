from __future__ import annotations

from typing import Any, Callable, Iterable, List, Optional

from app.services.tools.calculator import calculator_tool
from app.services.tools.types import ToolResult
from app.services.tools.unit_converter import unit_converter_tool
from app.services.tools.weather import weather_tool


ToolFn = Callable[[str], Optional[ToolResult]]


_TOOLS: dict[str, ToolFn] = {
    "unit_converter": unit_converter_tool,
    "calculator": calculator_tool,
    "weather": weather_tool,
}

# Public: available tool keys (stable identifiers stored on Agent.toolsEnabled).
TOOL_KEYS: tuple[str, ...] = tuple(sorted(_TOOLS.keys()))


def is_tool_key(key: str) -> bool:
    """
    Returns True if `key` matches a registered tool.
    """
    return (key or "").strip() in _TOOLS


def normalize_tool_keys(keys: Iterable[str]) -> list[str]:
    """
    Normalize tool keys coming from storage / API:
    - strip whitespace
    - drop empty strings
    - de-duplicate (preserve order)
    """
    out: list[str] = []
    seen: set[str] = set()
    for k in keys:
        kk = (k or "").strip()
        if not kk or kk in seen:
            continue
        seen.add(kk)
        out.append(kk)
    return out


def run_enabled_tools(*, enabled: Iterable[str], user_text: str) -> list[ToolResult]:
    """
    Run any enabled tools that match the user text.

    Tools are deterministic and require no external API keys.
    """
    results: list[ToolResult] = []
    for key in normalize_tool_keys(enabled):
        fn = _TOOLS.get((key or "").strip())
        if fn is None:
            continue
        try:
            out = fn(user_text)
        except Exception as e:
            results.append(
                ToolResult(
                    tool=key,
                    used=True,
                    summary=f"{key}: error ({e.__class__.__name__})",
                    data={"error": str(e) or e.__class__.__name__},
                )
            )
            continue
        if out is None:
            continue
        results.append(out)
    return results


def format_tool_message(results: List[ToolResult]) -> tuple[str, dict[str, Any]]:
    """
    Produce a human-readable tool message + structured metadata.
    """
    lines = ["Tool results:"]
    items: list[dict[str, Any]] = []
    for r in results:
        lines.append(f"- {r.summary}")
        items.append({"tool": r.tool, "summary": r.summary, "data": r.data})
    return "\n".join(lines), {"toolResults": items}

