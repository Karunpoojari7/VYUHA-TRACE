"""Location Service database repository."""

from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.location.models import Consent, Device, LocationEvent, LocationSession


class LocationRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_device(
        self,
        *,
        owner_user_id: str,
        device_name: str,
        device_type: str,
        device_fingerprint_hmac: str,
    ) -> Device:
        device = Device(
            owner_user_id=owner_user_id,
            device_name=device_name,
            device_type=device_type,
            device_fingerprint_hmac=device_fingerprint_hmac,
        )
        self.db.add(device)
        await self.db.flush()
        return device

    async def get_device(self, device_id: str) -> Device | None:
        stmt = select(Device).where(Device.id == device_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_devices(self, owner_user_id: str) -> list[Device]:
        stmt = (
            select(Device)
            .where(Device.owner_user_id == owner_user_id)
            .order_by(Device.created_at.desc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def create_consent(
        self,
        *,
        user_id: str,
        device_id: str | None,
        purpose: str,
        consent_version: str,
        expires_at: datetime,
    ) -> Consent:
        consent = Consent(
            user_id=user_id,
            device_id=device_id,
            purpose=purpose,
            consent_version=consent_version,
            expires_at=expires_at,
        )
        self.db.add(consent)
        await self.db.flush()
        return consent

    async def get_consent(self, consent_id: str) -> Consent | None:
        stmt = select(Consent).where(Consent.id == consent_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_consents(self, user_id: str) -> list[Consent]:
        stmt = (
            select(Consent)
            .where(Consent.user_id == user_id)
            .order_by(Consent.granted_at.desc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def revoke_consent(self, consent: Consent, reason: str | None = None) -> Consent:
        consent.revoked_at = datetime.now(timezone.utc)
        consent.revocation_reason = reason
        await self.db.flush()
        return consent

    async def create_session(
        self,
        *,
        user_id: str,
        device_id: str,
        consent_id: str,
        expires_at: datetime,
    ) -> LocationSession:
        session = LocationSession(
            user_id=user_id,
            device_id=device_id,
            consent_id=consent_id,
            expires_at=expires_at,
        )
        self.db.add(session)
        await self.db.flush()
        return session

    async def get_session(self, session_id: str) -> LocationSession | None:
        stmt = select(LocationSession).where(LocationSession.id == session_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_sessions(self, user_id: str) -> list[LocationSession]:
        stmt = (
            select(LocationSession)
            .where(LocationSession.user_id == user_id)
            .order_by(LocationSession.started_at.desc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def stop_session(self, session: LocationSession) -> LocationSession:
        session.status = "stopped"
        session.stopped_at = datetime.now(timezone.utc)
        await self.db.flush()
        return session

    async def create_location_event(self, event: LocationEvent) -> LocationEvent:
        self.db.add(event)
        await self.db.flush()
        return event

    async def get_latest_event(self, user_id: str) -> LocationEvent | None:
        stmt = (
            select(LocationEvent)
            .where(LocationEvent.user_id == user_id)
            .order_by(LocationEvent.captured_at.desc())
            .limit(1)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_history(self, user_id: str, limit: int = 50) -> list[LocationEvent]:
        stmt = (
            select(LocationEvent)
            .where(LocationEvent.user_id == user_id)
            .order_by(LocationEvent.captured_at.desc())
            .limit(limit)
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def purge_expired_events(self, now: datetime | None = None) -> int:
        cutoff = now or datetime.now(timezone.utc)
        stmt = delete(LocationEvent).where(LocationEvent.retention_expires_at <= cutoff)
        result = await self.db.execute(stmt)
        await self.db.flush()
        return int(result.rowcount or 0)
