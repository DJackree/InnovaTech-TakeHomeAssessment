from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MockLLM:
    """
    Simple deterministic "LLM" used to prove the real-time + persistence flow.
    This keeps the system runnable without external API keys.
    """

    async def ping(self) -> tuple[bool, str | None]:
        # Always healthy: no network dependency.
        return True, None

    async def reply(
        self,
        *,
        system_prompt: str | None,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str:
        """
        Match the `LLM` protocol used by the WebSocket handler.
        Produces a deterministic response based on the latest user message.
        """
        last_user = ""
        for m in reversed(messages or []):
            if (m.get("role") or "").strip().lower() == "user":
                last_user = (m.get("content") or "").strip()
                break

        if not last_user:
            return "Mock assistant: Please send a message so I can help."

        # Keep it simple: echo + light guidance (reviewer-friendly).
        if system_prompt and "travel" in system_prompt.lower():
            return (
                "Travel agent (mock): I can help plan your trip. "
                "Where are you going, when are you traveling, and what's your budget?"
            )
        if system_prompt and "construction" in system_prompt.lower():
            return (
                "Construction agent (mock): Tell me the project type, rough dimensions, "
                "and constraints (timeline, budget, materials)."
            )
        return f"Mock assistant: You said: \"{last_user}\""

