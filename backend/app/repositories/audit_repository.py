"""Append-only audit log repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog


class AuditRepository:
    """Append-only repository for security & compliance audit logs."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def append(
        self,
        *,
        event_type: str,
        action: str,
        status: str,
        actor_user_id: str | None = None,
        actor_role: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        ip_address: str | None = None,
        details: dict | None = None,
        summary: str | None = None,
    ) -> AuditLog:
        """Append a new immutable audit record."""
        entry = AuditLog(
            event_type=event_type,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            status=status,
            ip_address=ip_address,
            details=details,
            summary=summary,
        )
        self.db.add(entry)
        await self.db.flush()
        return entry

    async def list_for_actor(self, actor_user_id: str, limit: int = 50) -> list[AuditLog]:
        stmt = (
            select(AuditLog)
            .where(AuditLog.actor_user_id == actor_user_id)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
