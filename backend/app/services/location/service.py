"""Location Service business logic enforcing consent, device ownership, and retention."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AuthorizationError, NotFoundError, ValidationError
from app.core.security import compute_hmac_fingerprint
from app.repositories.audit_repository import AuditRepository
from app.services.identity.validators import analyze_ip
from app.services.location.consent import ensure_utc, validate_active_consent
from app.services.location.geospatial import format_ewkt_point
from app.services.location.models import Consent, Device, LocationEvent, LocationSession
from app.services.location.repository import LocationRepository
from app.services.location.schemas import (
    ConsentCreateRequest,
    DeviceRegisterRequest,
    GPSIngestRequest,
    LocationSessionCreateRequest,
    PublicLocationEvidenceRequest,
)


class LocationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = LocationRepository(db)
        self.audit = AuditRepository(db)

    async def register_device(self, *, user_id: str, user_role: str, payload: DeviceRegisterRequest) -> Device:
        fp = compute_hmac_fingerprint(f"device:{user_id}:{payload.device_identifier}")
        device = await self.repo.create_device(
            owner_user_id=user_id,
            device_name=payload.device_name,
            device_type=payload.device_type,
            device_fingerprint_hmac=fp,
        )
        await self.audit.append(
            event_type="device_registered",
            action="register_device",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="device",
            resource_id=device.id,
        )
        return device

    async def create_consent(self, *, user_id: str, user_role: str, payload: ConsentCreateRequest) -> Consent:
        if payload.device_id is not None:
            device = await self.repo.get_device(payload.device_id)
            if device is None or device.owner_user_id != user_id:
                raise AuthorizationError("Cannot bind consent to a device you do not own")

        expires_at = datetime.now(timezone.utc) + timedelta(hours=payload.expires_in_hours)
        consent = await self.repo.create_consent(
            user_id=user_id,
            device_id=payload.device_id,
            purpose=payload.purpose,
            consent_version=payload.consent_version,
            expires_at=expires_at,
        )
        await self.audit.append(
            event_type="consent_granted",
            action="create_consent",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="consent",
            resource_id=consent.id,
            details={"consent_version": consent.consent_version},
        )
        return consent

    async def revoke_consent(self, *, user_id: str, user_role: str, consent_id: str) -> Consent:
        consent = await self.repo.get_consent(consent_id)
        if consent is None or consent.user_id != user_id:
            raise NotFoundError("Consent record not found")
        if consent.revoked_at is None:
            await self.repo.revoke_consent(consent, reason="revoked_by_user")
        await self.audit.append(
            event_type="consent_revoked",
            action="revoke_consent",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="consent",
            resource_id=consent.id,
        )
        return consent

    async def create_session(
        self, *, user_id: str, user_role: str, payload: LocationSessionCreateRequest
    ) -> LocationSession:
        device = await self.repo.get_device(payload.device_id)
        if device is None or device.owner_user_id != user_id or not device.is_active:
            raise AuthorizationError("Device not found or not owned by user")

        consent = await self.repo.get_consent(payload.consent_id)
        validate_active_consent(consent, expected_user_id=user_id)

        expires_at = min(
            datetime.now(timezone.utc) + timedelta(hours=payload.duration_hours),
            ensure_utc(consent.expires_at),
        )
        session = await self.repo.create_session(
            user_id=user_id,
            device_id=device.id,
            consent_id=consent.id,
            expires_at=expires_at,
        )
        await self.audit.append(
            event_type="location_session_started",
            action="create_session",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="location_session",
            resource_id=session.id,
        )
        return session

    async def stop_session(self, *, user_id: str, user_role: str, session_id: str) -> LocationSession:
        session = await self.repo.get_session(session_id)
        if session is None or session.user_id != user_id:
            raise NotFoundError("Location session not found")
        if session.status != "stopped":
            await self.repo.stop_session(session)
        await self.audit.append(
            event_type="location_session_stopped",
            action="stop_session",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="location_session",
            resource_id=session.id,
        )
        return session

    async def ingest_gps(self, *, user_id: str, user_role: str, payload: GPSIngestRequest) -> LocationEvent:
        settings = get_settings()
        session = await self.repo.get_session(payload.session_id)
        if session is None or session.user_id != user_id:
            raise AuthorizationError("Location session not found or unauthorized")
        if session.status != "active" or ensure_utc(session.expires_at) <= datetime.now(timezone.utc):
            raise AuthorizationError("Location session is not active")
        if session.device_id != payload.device_id:
            raise AuthorizationError("Device does not match location session")

        device = await self.repo.get_device(payload.device_id)
        if device is None or device.owner_user_id != user_id or not device.is_active:
            raise AuthorizationError("Device unauthorized or inactive")

        consent = await self.repo.get_consent(session.consent_id)
        validate_active_consent(consent, expected_user_id=user_id)

        now = datetime.now(timezone.utc)
        retention_days = settings.LOCATION_RETENTION_DAYS
        event = LocationEvent(
            user_id=user_id,
            device_id=device.id,
            session_id=session.id,
            consent_id=consent.id,
            source_type="authorized_gps",
            precision_level="precise",
            coordinates=format_ewkt_point(payload.longitude, payload.latitude),
            latitude=payload.latitude,
            longitude=payload.longitude,
            accuracy_meters=payload.accuracy_meters,
            verification_status="verified",
            provenance_json={
                "source": "authorized_gps_device",
                "consent_id": consent.id,
                "consent_version": consent.consent_version,
                "session_id": session.id,
            },
            captured_at=ensure_utc(payload.captured_at),
            received_at=now,
            retention_days=retention_days,
            retention_expires_at=now + timedelta(days=retention_days),
        )
        created = await self.repo.create_location_event(event)
        await self.audit.append(
            event_type="gps_location_ingested",
            action="ingest_gps",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="location_event",
            resource_id=created.id,
            details={"session_id": session.id, "precision": "precise"},
        )
        return created

    async def geolocate_ip(self, *, user_id: str, user_role: str, ip_address: str) -> dict[str, Any]:
        ip_info = analyze_ip(ip_address)
        if not ip_info.get("is_valid"):
            raise ValidationError("Invalid IP address")
        if not ip_info.get("is_public"):
            raise ValidationError("Private, loopback, or reserved IP addresses cannot be geolocated externally")

        settings = get_settings()
        now = datetime.now(timezone.utc)
        await self.audit.append(
            event_type="ip_geolocation_lookup",
            action="geolocate_ip",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            details={"ip_version": ip_info.get("version")},
        )

        if settings.GEOIP_DB_PATH and Path(settings.GEOIP_DB_PATH).exists():
            try:
                import geoip2.database

                with geoip2.database.Reader(settings.GEOIP_DB_PATH) as reader:
                    resp = reader.city(ip_info["normalized"])
                    return {
                        "available": True,
                        "precision": "approximate",
                        "ip_address": ip_info["normalized"],
                        "country": resp.country.name,
                        "country_iso": resp.country.iso_code,
                        "region": resp.subdivisions.most_specific.name if resp.subdivisions else None,
                        "city": resp.city.name,
                        "approximate_latitude": resp.location.latitude,
                        "approximate_longitude": resp.location.longitude,
                        "uncertainty_radius_km": resp.location.accuracy_radius,
                        "provider": "MaxMind GeoLite2",
                        "collected_at": now.isoformat(),
                        "limitations": [
                            "IP geolocation is approximate and must never be treated as exact person location."
                        ],
                    }
            except Exception as exc:
                return {
                    "available": False,
                    "precision": "none",
                    "ip_address": ip_info["normalized"],
                    "provider": "MaxMind GeoLite2",
                    "collected_at": now.isoformat(),
                    "reason": f"GeoIP lookup failed: {type(exc).__name__}",
                }

        return {
            "available": False,
            "precision": "none",
            "ip_address": ip_info["normalized"],
            "provider": "MaxMind GeoLite2",
            "collected_at": now.isoformat(),
            "reason": "Local GeoLite2 database is not configured (GEOIP_DB_PATH).",
        }

    async def submit_public_evidence(
        self, *, user_id: str, user_role: str, payload: PublicLocationEvidenceRequest
    ) -> LocationEvent:
        settings = get_settings()
        now = datetime.now(timezone.utc)
        retention_days = settings.LOCATION_RETENTION_DAYS
        event = LocationEvent(
            user_id=user_id,
            source_type="public_evidence",
            precision_level="public_evidence",
            coordinates=format_ewkt_point(payload.longitude, payload.latitude),
            latitude=payload.latitude,
            longitude=payload.longitude,
            source_url=payload.source_url,
            verification_status="unverified",
            provenance_json={
                "source_url": payload.source_url,
                "description": payload.description,
                "note": "User-submitted public geospatial evidence; not verified as live location.",
            },
            captured_at=ensure_utc(payload.observed_at) if payload.observed_at else now,
            received_at=now,
            retention_days=retention_days,
            retention_expires_at=now + timedelta(days=retention_days),
        )
        created = await self.repo.create_location_event(event)
        await self.audit.append(
            event_type="public_location_evidence_submitted",
            action="submit_public_evidence",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="location_event",
            resource_id=created.id,
        )
        return created

    async def get_my_latest(self, *, user_id: str, user_role: str) -> LocationEvent | None:
        await self.audit.append(
            event_type="location_latest_accessed",
            action="get_my_latest",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
        )
        return await self.repo.get_latest_event(user_id)

    async def get_my_history(self, *, user_id: str, user_role: str, limit: int = 50) -> list[LocationEvent]:
        await self.audit.append(
            event_type="location_history_accessed",
            action="get_my_history",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
        )
        return await self.repo.list_history(user_id, limit=limit)
