"""Identity Service ORM models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, JSONBType


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class Identifier(Base):
    """Encrypted digital identifier with keyed HMAC-SHA256 fingerprint for deduplication."""

    __tablename__ = "identifiers"
    __table_args__ = (
        UniqueConstraint("identifier_type", "hmac_fingerprint", name="uq_identifiers_type_hmac"),
        Index("ix_identifiers_owner_type", "owner_user_id", "identifier_type"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    identifier_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    encrypted_value: Mapped[str] = mapped_column(Text, nullable=False)
    hmac_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    normalized_preview: Mapped[str | None] = mapped_column(String(128), nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
