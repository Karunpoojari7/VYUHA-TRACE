"""Abstract AI provider interface decoupling AIService from specific backends."""

from abc import ABC, abstractmethod
from typing import Any


class BaseAIProvider(ABC):
    """Contract for optional local or self-hosted AI inference providers."""

    provider_name: str = "base"
    model: str = "unknown"

    @abstractmethod
    async def check_status(self) -> dict[str, Any]:
        """Return provider and model availability metadata."""

    @abstractmethod
    async def generate_json(
        self, *, system_prompt: str, user_prompt: str, retries: int = 1
    ) -> dict[str, Any] | None:
        """Generate structured JSON output or return None gracefully on failure."""
