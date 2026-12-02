"""Identity Service repository for encrypted identifier persistence."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import compute_hmac_fingerprint, encrypt_sensitive
from app.services.identity.models import Identifier


def _mask_identifier(identifier_type: str, value: str) -> str:
    if len(value) <= 4:
        return "***"
    if identifier_type == "email" and "@" in value:
        local, domain = value.split("@", 1)
        return f"{local[:2]}***@{domain}"
    return f"{value[:2]}***{value[-2:]}"


class IdentityRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def upsert_identifier(
        self,
        *,
        owner_user_id: str,
        identifier_type: str,
        normalized_value: str,
        metadata: dict | None = None,
    ) -> Identifier:
        fingerprint = compute_hmac_fingerprint(f"{identifier_type}:{normalized_value}")
        stmt = select(Identifier).where(
            Identifier.identifier_type == identifier_type,
            Identifier.hmac_fingerprint == fingerprint,
        )
        existing = (await self.db.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            existing.metadata_json = metadata
            await self.db.flush()
            return existing

        record = Identifier(
            owner_user_id=owner_user_id,
            identifier_type=identifier_type,
            encrypted_value=encrypt_sensitive(normalized_value),
            hmac_fingerprint=fingerprint,
            normalized_preview=_mask_identifier(identifier_type, normalized_value),
            metadata_json=metadata,
        )
        self.db.add(record)
        await self.db.flush()
        return record
