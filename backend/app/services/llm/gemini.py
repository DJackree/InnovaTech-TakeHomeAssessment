from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx


class GeminiError(RuntimeError):
    pass


@dataclass(frozen=True)
class GeminiLLM:
    api_key: str
    model: str
    base_url: str = "https://generativelanguage.googleapis.com"

    async def ping(self) -> tuple[bool, str | None]:
        """
        Lightweight connectivity/config sanity check for health endpoints.

        - Avoids generating tokens (does not call generateContent).
        - Verifies the configured model is reachable for this API key.
        """
        if not self.api_key:
            return False, "Missing GEMINI_API_KEY"
        if not self.model:
            return False, "Missing GEMINI_MODEL"

        # GET /v1/models/{model}?key=... should validate the model exists for this key.
        endpoint = f"/v1/models/{self.model}"
        timeout = httpx.Timeout(3.0, connect=1.5)
        async with httpx.AsyncClient(base_url=self.base_url, timeout=timeout) as client:
            try:
                resp = await client.get(endpoint, params={"key": self.api_key})
            except httpx.RequestError as e:
                return False, f"Gemini request failed: {e.__class__.__name__}"

        if resp.status_code >= 400:
            try:
                err = resp.json()
                message = (err.get("error") or {}).get("message") or resp.text
            except Exception:
                message = resp.text
            return False, f"Gemini error {resp.status_code}: {message}"

        return True, None

    async def reply(
        self,
        *,
        system_prompt: Optional[str],
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str:
        """
        Uses Google Gemini Generative Language API (v1) generateContent.
        Docs: https://ai.google.dev/gemini-api/docs
        """
        if not self.api_key:
            raise GeminiError("Missing GEMINI_API_KEY")

        # Convert OpenAI-style history into Gemini "contents".
        # Gemini roles are "user" and "model".
        contents: List[Dict[str, Any]] = []
        for m in messages:
            role = (m.get("role") or "").strip().lower()
            text = (m.get("content") or "").strip()
            if not text:
                continue
            if role == "assistant":
                gemini_role = "model"
            elif role == "user":
                gemini_role = "user"
            else:
                continue
            contents.append({"role": gemini_role, "parts": [{"text": text}]})

        # Some Gemini REST surfaces reject a top-level `systemInstruction` field (400 Unknown name).
        # To keep compatibility (including free-tier keys), we embed the system prompt into the
        # first user turn instead.
        if system_prompt:
            contents = [
                {
                    "role": "user",
                    "parts": [{"text": f"SYSTEM INSTRUCTIONS (follow exactly):\n{system_prompt.strip()}"}],
                },
                *contents,
            ]

        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }

        # Endpoint shape: /v1/models/{model}:generateContent?key=...
        # Using v1 instead of v1beta for better compatibility
        endpoint = f"/v1/models/{self.model}:generateContent"
        timeout = httpx.Timeout(30.0, connect=10.0)
        async with httpx.AsyncClient(base_url=self.base_url, timeout=timeout) as client:
            try:
                resp = await client.post(endpoint, params={"key": self.api_key}, json=payload)
            except httpx.RequestError as e:
                raise GeminiError(f"Gemini request failed: {e.__class__.__name__}") from e

        if resp.status_code >= 400:
            # Gemini errors commonly return {"error": {"message": "...", ...}}
            try:
                err = resp.json()
                message = (err.get("error") or {}).get("message") or resp.text
            except Exception:
                message = resp.text
            raise GeminiError(f"Gemini error {resp.status_code}: {message}")

        data = resp.json()
        try:
            candidates = data.get("candidates") or []
            if not candidates:
                raise GeminiError("No candidates in Gemini response")
            
            candidate = candidates[0]
            # Check if response was truncated
            finish_reason = candidate.get("finishReason", "")
            if finish_reason == "MAX_TOKENS":
                # Response was cut off due to token limit - log a warning but still return what we got
                # In production, you might want to retry with a higher limit
                pass
            
            content = candidate.get("content") or {}
            parts = content.get("parts") or []
            text = parts[0].get("text") if parts else ""
        except Exception as e:
            raise GeminiError("Unexpected Gemini response format") from e

        return (text or "").strip()

