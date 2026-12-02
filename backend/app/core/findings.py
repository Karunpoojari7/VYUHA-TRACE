"""Standardized Intelligence Finding schema shared across all four core services."""

import uuid
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class FindingType(StrEnum):
    DIRECTLY_OBSERVED_FACT = "directly_observed_fact"
    PROVIDER_REPORTED_INFO = "provider_reported_info"
    DERIVED_CONCLUSION = "derived_conclusion"
    AI_INTERPRETATION = "ai_interpretation"


class VerificationStatus(StrEnum):
    VERIFIED = "verified"
    PARTIAL = "partial"
    UNVERIFIED = "unverified"
    DISPUTED = "disputed"


class ConfidenceLevel(StrEnum):
    VERIFIED = "VERIFIED"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNVERIFIED = "UNVERIFIED"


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
