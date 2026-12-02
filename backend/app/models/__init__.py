"""Aggregate all ORM models so Alembic and SQLAlchemy metadata discover every table."""

from app.core.database import Base
from app.models.audit import AuditLog
from app.models.auth import Role, User, UserSession
from app.models.investigation import Investigation
from app.services.ai.models import AIReport
from app.services.identity.models import Identifier
from app.services.location.models import Consent, Device, LocationEvent, LocationSession
from app.services.osint.models import IntelligenceResult, OsintJob

__all__ = [
    "Base",
    "Role",
    "User",
    "UserSession",
    "AuditLog",
    "Investigation",
    "Identifier",
    "Device",
    "Consent",
    "LocationSession",
    "LocationEvent",
    "OsintJob",
    "IntelligenceResult",
    "AIReport",
]
