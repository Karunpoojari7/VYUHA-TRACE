"""OSINT Service ORM models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, JSONBType


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class OsintJob(Base):
    __tablename__ = "osint_jobs"
    __table_args__ = (
        Index("ix_osint_jobs_user_status", "requesting_user_id", "status"),
        Index("ix_osint_jobs_idempotency", "requesting_user_id", "idempotency_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    requesting_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    query_type: Mapped[str] = mapped_column(String(32), nullable=False)
    normalized_input_hmac: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    normalized_input_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    selected_providers: Mapped[list] = mapped_column(JSONBType, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    cancelled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    provider_errors: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)
    findings_summary: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class IntelligenceResult(Base):
    """Standard intelligence finding persisted with full provenance."""

    __tablename__ = "intelligence_results"
    __table_args__ = (
        Index("ix_intel_results_job", "osint_job_id"),
        Index("ix_intel_results_owner", "owner_user_id", "collected_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    osint_job_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("osint_jobs.id", ondelete="CASCADE"), nullable=True
    )
    investigation_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    finding_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_name: Mapped[str] = mapped_column(String(128), nullable=False)
    source_reference: Mapped[str] = mapped_column(Text, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence_level: Mapped[str] = mapped_column(String(32), nullable=False)
    data: Mapped[dict] = mapped_column(JSONBType, nullable=False, default=dict)
    limitations: Mapped[list] = mapped_column(JSONBType, nullable=False, default=list)
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
