"""Optional local Ollama HTTP client implementing BaseAIProvider with context limits."""

import json
from typing import Any

import httpx

from app.core.config import get_settings
from app.services.ai.provider import BaseAIProvider


class OllamaClient(BaseAIProvider):
    provider_name = "ollama"

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: float | None = None,
        max_context_chars: int = 12000,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL
        self.timeout_seconds = (
            timeout_seconds if timeout_seconds is not None else settings.OLLAMA_TIMEOUT_SECONDS
        )
        self.max_context_chars = max_context_chars

    async def check_status(self) -> dict[str, Any]:
        """Check if Ollama is reachable and whether the configured model is available."""
        try:
            async with httpx.AsyncClient(timeout=min(self.timeout_seconds, 5.0)) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                if resp.status_code != 200:
                    return {
                        "available": False,
                        "provider": self.provider_name,
                        "base_url": self.base_url,
                        "configured_model": self.model,
                        "model_available": False,
                        "reason": f"HTTP {resp.status_code}",
                    }
                models = [
                    m.get("name") for m in resp.json().get("models", []) if isinstance(m, dict)
                ]
                return {
                    "available": True,
                    "provider": self.provider_name,
                    "base_url": self.base_url,
                    "configured_model": self.model,
                    "model_available": self.model in models,
                    "available_models": models,
                }
        except Exception as exc:
            return {
                "available": False,
                "provider": self.provider_name,
                "base_url": self.base_url,
                "configured_model": self.model,
                "model_available": False,
                "reason": f"Ollama unreachable ({type(exc).__name__})",
            }

    async def generate_json(
        self, *, system_prompt: str, user_prompt: str, retries: int = 1
    ) -> dict[str, Any] | None:
        """Send a structured JSON generation request to Ollama; returns None on failure."""
        bounded_prompt = user_prompt[: self.max_context_chars]
        payload = {
            "model": self.model,
            "system": system_prompt,
            "prompt": bounded_prompt,
            "format": "json",
            "stream": False,
            "think": False,
            "options": {"temperature": 0.1, "num_ctx": 4096},
        }
        for _attempt in range(retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    resp = await client.post(f"{self.base_url}/api/generate", json=payload)
                    if resp.status_code == 200:
                        body = resp.json()
                        raw_text = body.get("response", "")
                        parsed = json.loads(raw_text)
                        if isinstance(parsed, dict):
                            return parsed
            except Exception:
                continue
        return None
