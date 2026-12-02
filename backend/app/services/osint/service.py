"""OSINT Service business logic with job deduplication, isolation, and audit logging."""

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.findings import ConfidenceLevel, FindingType, IntelligenceFinding, VerificationStatus
from app.core.security import compute_hmac_fingerprint, encrypt_sensitive
from app.repositories.audit_repository import AuditRepository
from app.services.osint.job_manager import (
    execute_providers_isolated,
    get_providers_for_query,
    run_osint_job_task,
)
from app.services.osint.models import IntelligenceResult, OsintJob
from app.services.osint.repository import OsintRepository
from app.services.osint.schemas import OsintJobCreateRequest, OsintJobResponse


def _to_finding(row: IntelligenceResult) -> IntelligenceFinding:
    return IntelligenceFinding(
        finding_id=row.id,
        finding_type=FindingType(row.finding_type),
        source_name=row.source_name,
        source_reference=row.source_reference,
        observed_at=row.observed_at,
        collected_at=row.collected_at,
        verification_status=VerificationStatus(row.verification_status),
        confidence_level=ConfidenceLevel(row.confidence_level),
        data=row.data,
        limitations=row.limitations,
    )


class OsintService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = OsintRepository(db)
        self.audit = AuditRepository(db)

    async def create_and_run_job(
        self, *, user_id: str, user_role: str, payload: OsintJobCreateRequest
    ) -> OsintJobResponse:
        # Idempotency / deduplication check
        if payload.idempotency_key:
            existing = await self.repo.get_by_idempotency(user_id, payload.idempotency_key)
            if existing is not None:
                rows = await self.repo.get_job_findings(existing.id)
                return self._build_response(existing, [_to_finding(r) for r in rows])

        providers = get_providers_for_query(payload.query_type, payload.providers)
        normalized_value = providers[0].validate_input(payload.query_type, payload.value)

        job = OsintJob(
            requesting_user_id=user_id,
            query_type=payload.query_type,
            normalized_input_hmac=compute_hmac_fingerprint(
                f"osint:{payload.query_type}:{normalized_value}"
            ),
            normalized_input_encrypted=encrypt_sensitive(normalized_value),
            selected_providers=[p.provider_name for p in providers],
            status="pending",
            idempotency_key=payload.idempotency_key,
        )
        await self.repo.create_job(job)

        await self.audit.append(
            event_type="osint_job_created",
            action="create_osint_job",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="osint_job",
            resource_id=job.id,
            details={"query_type": payload.query_type, "providers": job.selected_providers},
        )

        if payload.execute_sync:
            job.status = "running"
            job.started_at = datetime.now(timezone.utc)
            findings, errors = await execute_providers_isolated(
                payload.query_type, normalized_value, providers
            )
            for f in findings:
                self.db.add(
                    IntelligenceResult(
                        id=f.finding_id,
                        owner_user_id=user_id,
                        osint_job_id=job.id,
                        finding_type=f.finding_type.value,
                        source_name=f.source_name,
                        source_reference=f.source_reference,
                        verification_status=f.verification_status.value,
                        confidence_level=f.confidence_level.value,
                        data=f.data,
                        limitations=f.limitations,
                        observed_at=f.observed_at,
                        collected_at=f.collected_at,
                    )
                )
            job.provider_errors = errors or None
            job.findings_summary = {"finding_count": len(findings), "error_count": len(errors)}
            job.status = "completed" if findings or not errors else "failed"
            job.completed_at = datetime.now(timezone.utc)
            await self.db.flush()
            return self._build_response(job, findings)

        await self.db.commit()
        run_osint_job_task.delay(job.id)
        return self._build_response(job, [])

    async def get_job_status(self, *, user_id: str, job_id: str) -> OsintJobResponse:
        job = await self.repo.get_job(job_id)
        if job is None or job.requesting_user_id != user_id:
            raise NotFoundError("OSINT job not found")
        rows = await self.repo.get_job_findings(job.id)
        return self._build_response(job, [_to_finding(r) for r in rows])

    async def list_jobs(self, *, user_id: str, limit: int = 25) -> list[OsintJobResponse]:
        jobs = await self.repo.list_jobs(user_id, limit=limit)
        results: list[OsintJobResponse] = []
        for j in jobs:
            rows = await self.repo.get_job_findings(j.id)
            results.append(self._build_response(j, [_to_finding(r) for r in rows]))
        return results

    async def cancel_job(self, *, user_id: str, user_role: str, job_id: str) -> OsintJobResponse:
        job = await self.repo.get_job(job_id)
        if job is None or job.requesting_user_id != user_id:
            raise NotFoundError("OSINT job not found")
        job.cancelled = True
        if job.status in ("pending", "running"):
            job.status = "cancelled"
            job.completed_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.audit.append(
            event_type="osint_job_cancelled",
            action="cancel_osint_job",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="osint_job",
            resource_id=job.id,
        )
        rows = await self.repo.get_job_findings(job.id)
        return self._build_response(job, [_to_finding(r) for r in rows])

    @staticmethod
    def _build_response(job: OsintJob, findings: list[IntelligenceFinding]) -> OsintJobResponse:
        return OsintJobResponse(
            job_id=job.id,
            query_type=job.query_type,
            status=job.status,
            selected_providers=list(job.selected_providers),
            cancelled=job.cancelled,
            provider_errors=job.provider_errors,
            findings=findings,
            findings_summary=job.findings_summary,
            started_at=job.started_at,
            completed_at=job.completed_at,
            created_at=job.created_at,
        )
