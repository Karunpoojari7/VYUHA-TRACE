"""Base provider-adapter contract for VYUHA TRACE OSINT Service."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.core.findings import IntelligenceFinding


@dataclass
class ProviderExecutionResult:
    provider_name: str
    version: str
    success: bool
    findings: list[IntelligenceFinding] = field(default_factory=list)
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseOSINTProvider(ABC):
    """Abstract base class all OSINT provider adapters must implement."""

    provider_name: str = "base"
    version: str = "1.0.0"
    supported_query_types: frozenset[str] = frozenset()
    timeout_seconds: float = 10.0

    @abstractmethod
    def validate_input(self, query_type: str, value: str) -> str:
        """Validate and normalize input for this provider. Raises ValidationError on invalid input."""

    @abstractmethod
    async def execute(self, query_type: str, normalized_value: str) -> ProviderExecutionResult:
        """Execute intelligence gathering against real public sources."""
