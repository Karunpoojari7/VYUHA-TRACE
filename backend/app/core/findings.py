"""Standardized Intelligence Finding schema shared across all four core services."""

import uuid
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class FindingType(StrEnum):
    DIRECTLY_OBSERVED_FACT = "directly_observed_fact"
    PROVIDER_REPORTED_INFO = "provider_reported_info"
    DERIVED_CONCLUSION = "derived_conclusion"
    AI_INTERPRETATION = "ai_interpretation"


class VerificationStatus(StrEnum):
    VERIFIED = "verified"
    INFERRED = "inferred"
    UNAVAILABLE = "unavailable"
    PARTIAL = "partial"
    UNVERIFIED = "unverified"
    DISPUTED = "disputed"


class ConfidenceLevel(StrEnum):
    VERIFIED = "VERIFIED"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNVERIFIED = "UNVERIFIED"


_CONFIDENCE_SCORES: dict[ConfidenceLevel, float] = {
    ConfidenceLevel.VERIFIED: 1.0,
    ConfidenceLevel.HIGH: 0.9,
    ConfidenceLevel.MEDIUM: 0.6,
    ConfidenceLevel.LOW: 0.3,
    ConfidenceLevel.UNVERIFIED: 0.0,
}


class IntelligenceFinding(BaseModel):
    """Canonical intelligence finding with full provenance and limitations."""

    finding_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    finding_type: FindingType
    source_name: str
    source_reference: str
    observed_at: datetime | None = None
    collected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    verification_status: VerificationStatus
    confidence_level: ConfidenceLevel
    data: dict[str, Any] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
    service_origin: str | None = None
    investigation_id: str | None = None
    supporting_finding_ids: list[str] = Field(default_factory=list)

    # Normalized v2 provenance fields (auto-populated for backward compatibility)
    key: str | None = None
    label: str | None = None
    value: Any = None
    verification: Literal["verified", "inferred", "unavailable"] | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    source: str | None = None
    source_url: str | None = None
    retrieved_at: datetime | None = None
    cached: bool = False
    evidence: str | None = None
    limitation: str | None = None

    @model_validator(mode="after")
    def _populate_normalized_fields(self) -> "IntelligenceFinding":
        if self.verification is None:
            if self.verification_status == VerificationStatus.VERIFIED:
                self.verification = "verified"
            elif self.verification_status in (
                VerificationStatus.INFERRED,
                VerificationStatus.PARTIAL,
                VerificationStatus.DISPUTED,
            ):
                self.verification = "inferred"
            else:
                self.verification = "unavailable"
        if self.confidence is None:
            self.confidence = _CONFIDENCE_SCORES.get(self.confidence_level, 0.0)
        if self.key is None:
            self.key = self.source_name
        if self.label is None:
            self.label = self.source_name.replace("_", " ").title()
        if self.value is None:
            self.value = self.data
        if self.source is None:
            self.source = self.source_name
        if self.source_url is None:
            self.source_url = self.source_reference
        if self.retrieved_at is None:
            self.retrieved_at = self.collected_at
        if self.limitation is None and self.limitations:
            self.limitation = self.limitations[0]
        if self.evidence is None:
            self.evidence = f"{self.source_name} ({self.source_reference})"
        return self
