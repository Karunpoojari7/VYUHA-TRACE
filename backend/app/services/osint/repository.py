"""OSINT Service database repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.osint.models import IntelligenceResult, OsintJob


class OsintRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_idempotency(
        self, requesting_user_id: str, idempotency_key: str
    ) -> OsintJob | None:
        stmt = select(OsintJob).where(
            OsintJob.requesting_user_id == requesting_user_id,
            OsintJob.idempotency_key == idempotency_key,
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create_job(self, job: OsintJob) -> OsintJob:
        self.db.add(job)
        await self.db.flush()
        return job

    async def get_job(self, job_id: str) -> OsintJob | None:
        stmt = select(OsintJob).where(OsintJob.id == job_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_jobs(self, requesting_user_id: str, limit: int = 25) -> list[OsintJob]:
        stmt = (
            select(OsintJob)
            .where(OsintJob.requesting_user_id == requesting_user_id)
            .order_by(OsintJob.created_at.desc())
            .limit(limit)
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_job_findings(self, job_id: str) -> list[IntelligenceResult]:
        stmt = (
            select(IntelligenceResult)
            .where(IntelligenceResult.osint_job_id == job_id)
            .order_by(IntelligenceResult.collected_at.asc())
        )
        return list((await self.db.execute(stmt)).scalars().all())
