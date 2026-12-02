"""Identity Service business logic with provenance, encryption, and audit logging."""

import asyncio
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.findings import ConfidenceLevel, FindingType, IntelligenceFinding, VerificationStatus
from app.repositories.audit_repository import AuditRepository
from app.services.identity.providers.username_probe import check_public_username_profiles
from app.services.identity.repository import IdentityRepository
from app.services.identity.schemas import IdentityResponse
from app.services.identity.validators import (
    analyze_email,
    analyze_imei,
    analyze_ip,
    analyze_phone,
    normalize_username,
)


def _lookup_geoip_if_available(ip_str: str) -> dict[str, Any] | None:
    settings = get_settings()
    if not settings.GEOIP_DB_PATH or not Path(settings.GEOIP_DB_PATH).exists():
        return None
    try:
        import geoip2.database

        with geoip2.database.Reader(settings.GEOIP_DB_PATH) as reader:
            resp = reader.city(ip_str)
            return {
                "country_iso": resp.country.iso_code,
                "country_name": resp.country.name,
                "region": resp.subdivisions.most_specific.name if resp.subdivisions else None,
                "city": resp.city.name,
                "approximate_latitude": resp.location.latitude,
                "approximate_longitude": resp.location.longitude,
                "accuracy_radius_km": resp.location.accuracy_radius,
                "precision": "approximate_ip_geolocation",
            }
    except Exception:
        return None


class IdentityService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = IdentityRepository(db)
        self.audit = AuditRepository(db)

    async def investigate_phone(
        self,
        *,
        user_id: str,
        user_role: str,
        phone_number: str,
        default_region: str | None = "IN",
    ) -> IdentityResponse:
        meta = analyze_phone(phone_number, default_region=default_region)
        is_valid = bool(meta.get("is_valid"))
        normalized = meta.get("normalized", phone_number)

        await self.repo.upsert_identifier(
            owner_user_id=user_id,
            identifier_type="phone",
            normalized_value=normalized,
            metadata=meta,
        )
        await self.audit.append(
            event_type="identity_lookup",
            action="phone_intelligence",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="identifier",
            details={"identifier_type": "phone", "is_valid": is_valid},
        )

        limitations = [
            "Phone number analysis provides numbering-plan metadata only.",
            "Phone numbers cannot independently reveal subscriber identity, call records, tower positions, or exact GPS coordinates.",
        ]
        finding = IntelligenceFinding(
            finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
            source_name="phonenumbers",
            source_reference="libphonenumber_metadata",
            verification_status=VerificationStatus.VERIFIED if is_valid else VerificationStatus.UNVERIFIED,
            confidence_level=ConfidenceLevel.HIGH if is_valid else ConfidenceLevel.LOW,
            data=meta,
            limitations=limitations,
        )
        return IdentityResponse(
            identifier_type="phone",
            normalized_value=normalized,
            is_valid=is_valid,
            metadata=meta,
            findings=[finding],
            limitations=limitations,
        )

    async def investigate_email(
        self,
        *,
        user_id: str,
        user_role: str,
        email: str,
        check_dns: bool = True,
    ) -> IdentityResponse:
        meta = await asyncio.to_thread(analyze_email, email, check_dns)
        is_valid = bool(meta.get("is_valid"))
        normalized = meta.get("normalized", email.lower())

        await self.repo.upsert_identifier(
            owner_user_id=user_id,
            identifier_type="email",
            normalized_value=normalized,
            metadata=meta,
        )
        await self.audit.append(
            event_type="identity_lookup",
            action="email_intelligence",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="identifier",
            details={"identifier_type": "email", "is_valid": is_valid},
        )

        limitations = [
            "Email intelligence inspects syntax and public domain DNS (MX/SPF/DMARC) only.",
            "Does not verify mailbox existence, access private mailboxes, or harvest credentials.",
        ]
        finding = IntelligenceFinding(
            finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
            source_name="email_validator_dnspython",
            source_reference=f"dns:{meta.get('domain', 'invalid')}",
            verification_status=VerificationStatus.VERIFIED if is_valid else VerificationStatus.UNVERIFIED,
            confidence_level=ConfidenceLevel.HIGH if is_valid else ConfidenceLevel.LOW,
            data=meta,
            limitations=limitations,
        )
        return IdentityResponse(
            identifier_type="email",
            normalized_value=normalized,
            is_valid=is_valid,
            metadata=meta,
            findings=[finding],
            limitations=limitations,
        )

    async def investigate_username(
        self,
        *,
        user_id: str,
        user_role: str,
        username: str,
        platforms: list[str] | None = None,
    ) -> IdentityResponse:
        meta = normalize_username(username)
        is_valid = bool(meta["is_valid"])
        normalized = meta["normalized"]

        findings: list[IntelligenceFinding] = []
        if is_valid:
            checks = await check_public_username_profiles(normalized, platforms=platforms)
            meta["platform_checks"] = [
                {
                    "platform": c.platform,
                    "url": c.url,
                    "status": c.status,
                    "http_status": c.http_status,
                    "confidence": c.confidence,
                }
                for c in checks
            ]
            for c in checks:
                findings.append(
                    IntelligenceFinding(
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name=f"public_profile_{c.platform}",
                        source_reference=c.url or f"allowlist:{c.platform}",
                        verification_status=(
                            VerificationStatus.PARTIAL if c.status == "found" else VerificationStatus.UNVERIFIED
                        ),
                        confidence_level=ConfidenceLevel(c.confidence),
                        data={
                            "platform": c.platform,
                            "status": c.status,
                            "http_status": c.http_status,
                        },
                        limitations=["Username match across platforms does not prove same real-world owner."],
                    )
                )

        await self.repo.upsert_identifier(
            owner_user_id=user_id,
            identifier_type="username",
            normalized_value=normalized,
            metadata=meta,
        )
        await self.audit.append(
            event_type="identity_lookup",
            action="username_intelligence",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="identifier",
            details={"identifier_type": "username", "is_valid": is_valid},
        )

        limitations = [
            "Only public allowlisted platform URLs are checked without bypassing authentication or CAPTCHAs.",
            "Identical usernames across different platforms may belong to unrelated individuals.",
        ]
        return IdentityResponse(
            identifier_type="username",
            normalized_value=normalized,
            is_valid=is_valid,
            metadata=meta,
            findings=findings,
            limitations=limitations,
        )

    async def investigate_ip(
        self,
        *,
        user_id: str,
        user_role: str,
        ip_address: str,
    ) -> IdentityResponse:
        meta = analyze_ip(ip_address)
        is_valid = bool(meta.get("is_valid"))
        normalized = meta.get("normalized", ip_address)

        limitations = [
            "IP geolocation is approximate (city/region level at best) and never represents exact person location."
        ]
        if is_valid and meta.get("is_public"):
            geo = _lookup_geoip_if_available(normalized)
            if geo is not None:
                meta["geolocation"] = geo
            else:
                meta["geolocation"] = None
                limitations.append("Local MaxMind GeoLite2 database is not configured (GEOIP_DB_PATH).")
        elif is_valid and not meta.get("is_public"):
            limitations.append("Private, loopback, or reserved IP addresses are excluded from external GeoIP lookups.")

        await self.repo.upsert_identifier(
            owner_user_id=user_id,
            identifier_type="ip",
            normalized_value=normalized,
            metadata=meta,
        )
        await self.audit.append(
            event_type="identity_lookup",
            action="ip_intelligence",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="identifier",
            details={"identifier_type": "ip", "is_valid": is_valid},
        )

        finding = IntelligenceFinding(
            finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
            source_name="ipaddress_classification",
            source_reference=f"ip:{normalized}",
            verification_status=VerificationStatus.VERIFIED if is_valid else VerificationStatus.UNVERIFIED,
            confidence_level=ConfidenceLevel.HIGH if is_valid else ConfidenceLevel.LOW,
            data=meta,
            limitations=limitations,
        )
        return IdentityResponse(
            identifier_type="ip",
            normalized_value=normalized,
            is_valid=is_valid,
            metadata=meta,
            findings=[finding],
            limitations=limitations,
        )

    async def investigate_imei(
        self,
        *,
        user_id: str,
        user_role: str,
        imei: str,
    ) -> IdentityResponse:
        meta = analyze_imei(imei)
        is_valid = bool(meta.get("is_valid"))
        normalized = meta.get("normalized", imei)

        await self.repo.upsert_identifier(
            owner_user_id=user_id,
            identifier_type="imei",
            normalized_value=normalized,
            metadata=meta,
        )
        await self.audit.append(
            event_type="identity_lookup",
            action="imei_validation",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="identifier",
            details={"identifier_type": "imei", "is_valid": is_valid},
        )

        limitations = [
            "Luhn checksum and 15-digit format validation do not verify real-world device authenticity.",
            "IMEI numbers cannot be used for unauthorized device tracking or GPS lookup.",
        ]
        finding = IntelligenceFinding(
            finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
            source_name="imei_luhn_validator",
            source_reference="internal_luhn_check",
            verification_status=VerificationStatus.VERIFIED if is_valid else VerificationStatus.UNVERIFIED,
            confidence_level=ConfidenceLevel.HIGH if is_valid else ConfidenceLevel.LOW,
            data=meta,
            limitations=limitations,
        )
        return IdentityResponse(
            identifier_type="imei",
            normalized_value=normalized,
            is_valid=is_valid,
            metadata=meta,
            findings=[finding],
            limitations=limitations,
        )
