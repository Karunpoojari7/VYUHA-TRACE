"""Consent validation logic for Location Service."""

from datetime import datetime, timezone

from app.core.exceptions import AuthorizationError
from app.services.location.models import Consent


def ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def validate_active_consent(consent: Consent | None, *, expected_user_id: str) -> Consent:
    """Verify consent exists, belongs to user, is not revoked, and has not expired."""
    if consent is None or consent.user_id != expected_user_id:
        raise AuthorizationError("Valid location consent is required")
    if consent.revoked_at is not None:
        raise AuthorizationError("Location consent has been revoked")
    if ensure_utc(consent.expires_at) <= datetime.now(timezone.utc):
        raise AuthorizationError("Location consent has expired")
    return consent
