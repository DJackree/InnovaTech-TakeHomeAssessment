from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Protocol

from app.core.config import settings
from app.services.llm.gemini import GeminiLLM
from app.services.llm.mock import MockLLM


class LLM(Protocol):
    async def reply(
        self,
        *,
        system_prompt: Optional[str],
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str: ...


@dataclass(frozen=True)
class _LLMRegistry:
    gemini: GeminiLLM
    mock: MockLLM


_registry: _LLMRegistry | None = None


def get_llm() -> LLM:
    """
    Returns the configured LLM implementation.
    Env vars (see backend/env.example):
      - LLM_PROVIDER: gemini|mock
      - GEMINI_API_KEY, GEMINI_MODEL, GEMINI_BASE_URL
    """
    global _registry
    if _registry is None:
        _registry = _LLMRegistry(
            gemini=GeminiLLM(
                api_key=settings.gemini_api_key or "",
                model=settings.gemini_model,
                base_url=settings.gemini_base_url,
            ),
            mock=MockLLM(),
        )

    provider = (settings.llm_provider or "gemini").strip().lower()
    if provider == "mock":
        return _registry.mock
    # Default: Gemini
    return _registry.gemini

