from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MockLLM:
    """
    Simple deterministic "LLM" used to prove the real-time + persistence flow.
    This keeps the system runnable without external API keys.
    """

    async def reply(self, *, agent_key: str, user_text: str) -> str:
        cleaned = (user_text or "").strip()
        if not cleaned:
            return "Please send a message so I can help."

        if agent_key == "travel":
            return (
                "Travel agent (mock): I can help plan your trip. "
                "Where are you going, when, and what’s your budget?"
            )
        if agent_key == "construction":
            return (
                "Construction agent (mock): Tell me the project type, dimensions, "
                "and any constraints (materials, timeline, budget)."
            )
        return f"General agent (mock): You said: \"{cleaned}\""

