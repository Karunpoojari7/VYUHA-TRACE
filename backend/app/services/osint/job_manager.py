"""OSINT provider registry, failure-isolated execution, and Celery task."""

import asyncio
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select

from app.core.exceptions import ValidationError
from app.core.findings import IntelligenceFinding
from app.core.security import decrypt_sensitive
from app.core.sync_database import get_sync_db
from app.services.osint.dns.provider import DNSProvider
from app.services.osint.domain.provider import DomainProvider
from app.services.osint.email.provider import EmailOSINTProvider
from app.services.osint.ip.provider import IPOSINTProvider
from app.services.osint.models import IntelligenceResult, OsintJob
from app.services.osint.providers.base import BaseOSINTProvider, ProviderExecutionResult
from app.services.osint.username.provider import UsernameOSINTProvider
from app.workers.celery_app import celery_app

_PROVIDERS: dict[str, BaseOSINTProvider] = {
    "dnspython_resolver": DNSProvider(),
    "rdap_and_ct_domain": DomainProvider(),
    "controlled_username_osint": UsernameOSINTProvider(),
    "email_domain_osint": EmailOSINTProvider(),
    "ip_rdap_geoip": IPOSINTProvider(),
}


def get_providers_for_query(
    query_type: str, requested_providers: list[str] | None = None
) -> list[BaseOSINTProvider]:
    """Return matching providers for a query_type, optionally filtered by requested names."""
    eligible = [p for p in _PROVIDERS.values() if query_type in p.supported_query_types]
    if not eligible:
        raise ValidationError(f"Unsupported OSINT query type: {query_type!r}")
    if requested_providers:
        wanted = set(requested_providers)
        filtered = [p for p in eligible if p.provider_name in wanted]
        if not filtered:
            raise ValidationError(
                f"No eligible providers found for query_type={query_type!r} matching {sorted(wanted)}"
            )
        return filtered
    return eligible


async def _run_provider_isolated(
    provider: BaseOSINTProvider,
    query_type: str,
    value: str,
) -> ProviderExecutionResult:
    """Execute a single provider with timeout and exception isolation."""
    try:
        normalized = provider.validate_input(query_type, value)
        return await asyncio.wait_for(
            provider.execute(query_type, normalized),
            timeout=provider.timeout_seconds,
        )
    except asyncio.TimeoutError:
        return ProviderExecutionResult(
            provider_name=provider.provider_name,
            version=provider.version,
            success=False,
            error=f"Provider timed out after {provider.timeout_seconds}s",
        )
    except Exception as exc:
        return ProviderExecutionResult(
            provider_name=provider.provider_name,
            version=provider.version,
            success=False,
            error=f"{type(exc).__name__}: {exc}",
        )


async def execute_providers_isolated(
    query_type: str,
    value: str,
    providers: list[BaseOSINTProvider],
) -> tuple[list[IntelligenceFinding], dict[str, str]]:
    """Run all selected providers concurrently with strict failure isolation."""
    tasks = [_run_provider_isolated(p, query_type, value) for p in providers]
    results = await asyncio.gather(*tasks)

    all_findings: list[IntelligenceFinding] = []
    provider_errors: dict[str, str] = {}
    for res in results:
        if res.success:
            all_findings.extend(res.findings)
        if res.error:
            provider_errors[res.provider_name] = res.error
        elif not res.success and not res.error:
            provider_errors[res.provider_name] = "Provider returned no findings"
    return all_findings, provider_errors


@celery_app.task(name="osint.run_job", bind=True)
def run_osint_job_task(self: Any, job_id: str) -> dict[str, Any]:
    """Celery worker task executing an OSINT job using synchronous SQLAlchemy session."""
    with get_sync_db() as db:
        job = db.execute(select(OsintJob).where(OsintJob.id == job_id)).scalar_one_or_none()
        if job is None:
            return {"status": "not_found", "job_id": job_id}
        if job.cancelled:
            job.status = "cancelled"
            job.completed_at = datetime.now(timezone.utc)
            return {"status": "cancelled", "job_id": job_id}

        job.status = "running"
        job.started_at = datetime.now(timezone.utc)
        db.flush()

        raw_value = decrypt_sensitive(job.normalized_input_encrypted)
        providers = get_providers_for_query(job.query_type, job.selected_providers)

    # Execute network/DNS I/O outside DB transaction
    findings, errors = asyncio.run(execute_providers_isolated(job.query_type, raw_value, providers))

    with get_sync_db() as db:
        job = db.execute(select(OsintJob).where(OsintJob.id == job_id)).scalar_one()
        if job.cancelled:
            job.status = "cancelled"
            job.completed_at = datetime.now(timezone.utc)
            return {"status": "cancelled", "job_id": job_id}

        for f in findings:
            db.add(
                IntelligenceResult(
                    id=f.finding_id,
                    owner_user_id=job.requesting_user_id,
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
        job.findings_summary = {
            "finding_count": len(findings),
            "error_count": len(errors),
        }
        job.status = "completed" if findings or not errors else "failed"
        job.completed_at = datetime.now(timezone.utc)
        return {"status": job.status, "job_id": job.id, "finding_count": len(findings)}
