"""Unified Intelligence Pipeline endpoint (/api/v1/investigate)."""

import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.async_database import get_async_db
from app.core.correlation import correlate_findings
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.core.findings import IntelligenceFinding
from app.core.security import compute_hmac_fingerprint, encrypt_sensitive
from app.models.auth import User
from app.models.investigation import Investigation
from app.repositories.audit_repository import AuditRepository
from app.services.ai.schemas import AIAnalyzeRequest
from app.services.ai.service import AIService
from app.services.identity.service import IdentityService
from app.services.location.service import LocationService
from app.services.osint.schemas import OsintJobCreateRequest
from app.services.osint.service import OsintService
from app.workers.investigate_worker import run_investigation_task

router = APIRouter(prefix="/investigate", tags=["investigate"])


class InvestigateOptions(BaseModel):
    include_public_sources: bool = True
    include_authorized_location: bool = False
    generate_ai_report: bool = True


class InvestigateRequest(BaseModel):
    input_type: Literal["phone", "email", "username", "ip", "imei", "domain"]
    value: str = Field(min_length=2, max_length=255)
    services: list[Literal["identity", "osint", "location", "ai"]] = Field(
        default_factory=lambda: ["identity", "osint", "location", "ai"]
    )
    options: InvestigateOptions = Field(default_factory=InvestigateOptions)
    idempotency_key: str | None = Field(default=None, max_length=128)
    execute_sync: bool = True


class InvestigateResponse(BaseModel):
    success: bool = True
    investigation_id: str
    status: str
    input_type: str | None = None
    enabled_services: list[str] = Field(default_factory=list)
    service_statuses: dict[str, dict[str, Any]] = Field(default_factory=dict)
    created_at: datetime | None = None
    completed_at: datetime | None = None
    identity: dict[str, Any] = Field(default_factory=dict)
    osint: dict[str, Any] = Field(default_factory=lambda: {"findings": [], "sources": []})
    correlations: list[IntelligenceFinding] = Field(default_factory=list)
    location: dict[str, Any] = Field(
        default_factory=lambda: {
            "available": False,
            "precision": "none",
            "reason": "No authorized GPS evidence available.",
        }
    )
    ai_analysis: dict[str, Any] = Field(
        default_factory=lambda: {
            "summary": "",
            "confidence": "unverified",
            "limitations": [],
        }
    )


@router.post("", response_model=InvestigateResponse, status_code=status.HTTP_200_OK)
async def investigate(
    payload: InvestigateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> InvestigateResponse:
    """Unified intelligence pipeline connecting Identity, OSINT, Location, Correlation, and AI."""
    audit = AuditRepository(db)

    if payload.idempotency_key:
        stmt = select(Investigation).where(
            Investigation.owner_user_id == current_user.id,
            Investigation.idempotency_key == payload.idempotency_key,
        )
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            return InvestigateResponse(**existing.result_json)

    investigation_id = str(uuid.uuid4())
    requested = set(payload.services)
    now_utc = datetime.now(timezone.utc)

    # Async Celery execution path
    if not payload.execute_sync:
        queued_statuses = {svc: {"status": "queued"} for svc in sorted(requested)}
        queued_resp = InvestigateResponse(
            success=True,
            investigation_id=investigation_id,
            status="queued",
            input_type=payload.input_type,
            enabled_services=sorted(requested),
            service_statuses=queued_statuses,
            created_at=now_utc,
        )
        record = Investigation(
            id=investigation_id,
            owner_user_id=current_user.id,
            input_type=payload.input_type,
            normalized_input_hmac=compute_hmac_fingerprint(
                f"inv:{payload.input_type}:{payload.value.strip().lower()}"
            ),
            normalized_input_encrypted=encrypt_sensitive(payload.value.strip()),
            status="queued",
            idempotency_key=payload.idempotency_key,
            result_json=queued_resp.model_dump(mode="json"),
            created_at=now_utc,
        )
        db.add(record)
        await audit.append(
            event_type="unified_investigation_queued",
            action="investigate_async",
            status="queued",
            actor_user_id=current_user.id,
            actor_role=current_user.role_name,
            resource_type="investigation",
            resource_id=investigation_id,
            details={"input_type": payload.input_type, "services": sorted(requested)},
        )
        await db.commit()
        run_investigation_task.delay(
            investigation_id,
            sorted(requested),
            payload.options.model_dump(),
        )
        return queued_resp

    # Synchronous in-process execution path with independent service isolation
    all_findings: list[IntelligenceFinding] = []
    service_statuses: dict[str, dict[str, Any]] = {}
    identity_data: dict[str, Any] = {}
    osint_data: dict[str, Any] = {"findings": [], "sources": []}
    location_data: dict[str, Any] = {
        "available": False,
        "precision": "none",
        "reason": "No authorized GPS evidence available.",
    }
    ai_data: dict[str, Any] = {
        "summary": "",
        "confidence": "unverified",
        "limitations": [],
    }

    # 1. Identity Service
    if "identity" in requested:
        if payload.input_type in ("phone", "email", "username", "ip", "imei"):
            try:
                id_svc = IdentityService(db)
                if payload.input_type == "phone":
                    id_res = await id_svc.investigate_phone(
                        user_id=current_user.id,
                        user_role=current_user.role_name,
                        phone_number=payload.value,
                    )
                elif payload.input_type == "email":
                    id_res = await id_svc.investigate_email(
                        user_id=current_user.id,
                        user_role=current_user.role_name,
                        email=payload.value,
                        check_dns=payload.options.include_public_sources,
                    )
                elif payload.input_type == "username":
                    id_res = await id_svc.investigate_username(
                        user_id=current_user.id,
                        user_role=current_user.role_name,
                        username=payload.value,
                    )
                elif payload.input_type == "ip":
                    id_res = await id_svc.investigate_ip(
                        user_id=current_user.id,
                        user_role=current_user.role_name,
                        ip_address=payload.value,
                    )
                else:
                    id_res = await id_svc.investigate_imei(
                        user_id=current_user.id,
                        user_role=current_user.role_name,
                        imei=payload.value,
                    )
                for f in id_res.findings:
                    f.service_origin = "identity"
                    f.investigation_id = investigation_id
                identity_data = id_res.model_dump(mode="json")
                all_findings.extend(id_res.findings)
                service_statuses["identity"] = {
                    "status": "completed",
                    "finding_count": len(id_res.findings),
                }
            except Exception as exc:
                service_statuses["identity"] = {"status": "failed", "error": str(exc)}
        else:
            service_statuses["identity"] = {
                "status": "skipped",
                "reason": f"Not applicable for {payload.input_type}",
            }

    # 2. OSINT Service (applicable to domain, username, email, ip — NEVER phone or imei)
    if "osint" in requested:
        if payload.options.include_public_sources and payload.input_type in (
            "domain",
            "username",
            "email",
            "ip",
        ):
            try:
                osint_svc = OsintService(db)
                job_res = await osint_svc.create_and_run_job(
                    user_id=current_user.id,
                    user_role=current_user.role_name,
                    payload=OsintJobCreateRequest(
                        query_type=payload.input_type,
                        value=payload.value,
                        execute_sync=True,
                    ),
                )
                for f in job_res.findings:
                    f.service_origin = "osint"
                    f.investigation_id = investigation_id
                osint_data = {
                    "job_id": job_res.job_id,
                    "status": job_res.status,
                    "findings": [f.model_dump(mode="json") for f in job_res.findings],
                    "sources": sorted({f.source_name for f in job_res.findings}),
                    "provider_errors": job_res.provider_errors,
                }
                all_findings.extend(job_res.findings)
                service_statuses["osint"] = {
                    "status": job_res.status,
                    "finding_count": len(job_res.findings),
                }
            except Exception as exc:
                service_statuses["osint"] = {"status": "failed", "error": str(exc)}
        else:
            service_statuses["osint"] = {
                "status": "skipped",
                "reason": "Public OSINT disabled or inapplicable identifier",
            }

    # 3. Location Service
    if "location" in requested:
        if payload.input_type in ("phone", "imei"):
            location_data = {
                "available": False,
                "precision": "none",
                "reason": (
                    f"{payload.input_type.upper()} identifiers cannot independently reveal GPS location."
                ),
            }
            service_statuses["location"] = {
                "status": "skipped",
                "reason": "Phone/IMEI cannot reveal GPS",
            }
        elif payload.input_type == "ip":
            try:
                loc_svc = LocationService(db)
                location_data = await loc_svc.geolocate_ip(
                    user_id=current_user.id,
                    user_role=current_user.role_name,
                    ip_address=payload.value,
                )
                service_statuses["location"] = {"status": "completed"}
            except Exception as exc:
                location_data = {
                    "available": False,
                    "precision": "none",
                    "reason": str(exc),
                }
                service_statuses["location"] = {"status": "failed", "error": str(exc)}
        elif payload.options.include_authorized_location:
            try:
                loc_svc = LocationService(db)
                latest = await loc_svc.get_my_latest(
                    user_id=current_user.id, user_role=current_user.role_name
                )
                if latest is not None:
                    location_data = {
                        "available": True,
                        "precision": latest.precision_level,
                        "latitude": latest.latitude,
                        "longitude": latest.longitude,
                        "accuracy_meters": latest.accuracy_meters,
                        "captured_at": latest.captured_at.isoformat(),
                    }
                service_statuses["location"] = {"status": "completed"}
            except Exception as exc:
                service_statuses["location"] = {"status": "failed", "error": str(exc)}
        else:
            service_statuses["location"] = {
                "status": "skipped",
                "reason": "Authorized location not requested",
            }

    # 4. Deterministic Cross-Service Evidence Correlation
    correlations = correlate_findings(all_findings, investigation_id)

    # 5. AI Service (runs only after primary & correlated findings exist)
    if "ai" in requested and payload.options.generate_ai_report:
        try:
            ai_svc = AIService(db)
            ai_res = await ai_svc.analyze(
                user_id=current_user.id,
                user_role=current_user.role_name,
                payload=AIAnalyzeRequest(
                    investigation_id=investigation_id,
                    identifiers_analyzed=[{"type": payload.input_type, "value": "[PROTECTED]"}],
                    findings=[*all_findings, *correlations],
                    location_context=location_data,
                ),
            )
            ai_data = {
                "summary": ai_res.summary,
                "confidence": ai_res.confidence.value.lower(),
                "limitations": ai_res.limitations,
                "conflicts_detected": ai_res.conflicts_detected,
                "ollama_used": ai_res.ollama_used,
            }
            service_statuses["ai"] = {"status": "completed", "ollama_used": ai_res.ollama_used}
        except Exception as exc:
            service_statuses["ai"] = {"status": "failed", "error": str(exc)}

    active_statuses = [
        v.get("status") for v in service_statuses.values() if v.get("status") != "skipped"
    ]
    if active_statuses and all(s == "failed" for s in active_statuses):
        final_status = "failed"
    elif any(s == "failed" for s in active_statuses):
        final_status = "partially_completed"
    else:
        final_status = "completed"

    completed_utc = datetime.now(timezone.utc)
    response = InvestigateResponse(
        success=final_status != "failed",
        investigation_id=investigation_id,
        status=final_status,
        input_type=payload.input_type,
        enabled_services=sorted(requested),
        service_statuses=service_statuses,
        created_at=now_utc,
        completed_at=completed_utc,
        identity=identity_data,
        osint=osint_data,
        correlations=correlations,
        location=location_data,
        ai_analysis=ai_data,
    )

    record = Investigation(
        id=investigation_id,
        owner_user_id=current_user.id,
        input_type=payload.input_type,
        normalized_input_hmac=compute_hmac_fingerprint(
            f"inv:{payload.input_type}:{payload.value.strip().lower()}"
        ),
        normalized_input_encrypted=encrypt_sensitive(payload.value.strip()),
        status=final_status,
        idempotency_key=payload.idempotency_key,
        result_json=response.model_dump(mode="json"),
        created_at=now_utc,
        completed_at=completed_utc,
    )
    db.add(record)
    await db.flush()

    await audit.append(
        event_type="unified_investigation_completed",
        action="investigate",
        status=final_status,
        actor_user_id=current_user.id,
        actor_role=current_user.role_name,
        resource_type="investigation",
        resource_id=investigation_id,
        details={"input_type": payload.input_type, "services": sorted(requested)},
    )
    return response


class InvestigationSummary(BaseModel):
    investigation_id: str
    input_type: str
    status: str
    cancelled: bool
    created_at: datetime
    completed_at: datetime | None = None
    ai_confidence: str = "unverified"


@router.get("", response_model=list[InvestigationSummary])
async def list_investigations(
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: str | None = Query(default=None, alias="status"),
    input_type: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[InvestigationSummary]:
    """List investigations owned by the authenticated user with optional filters and pagination."""
    stmt = select(Investigation).where(Investigation.owner_user_id == current_user.id)
    if status_filter:
        stmt = stmt.where(Investigation.status == status_filter)
    if input_type:
        stmt = stmt.where(Investigation.input_type == input_type)
    stmt = stmt.order_by(Investigation.created_at.desc()).offset(offset).limit(limit)
    rows = list((await db.execute(stmt)).scalars().all())
    return [
        InvestigationSummary(
            investigation_id=r.id,
            input_type=r.input_type,
            status=r.status,
            cancelled=r.cancelled,
            created_at=r.created_at,
            completed_at=r.completed_at,
            ai_confidence=str(r.result_json.get("ai_analysis", {}).get("confidence", "unverified")),
        )
        for r in rows
    ]


@router.get("/{investigation_id}", response_model=InvestigateResponse)
async def get_investigation(
    investigation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> InvestigateResponse:
    stmt = select(Investigation).where(Investigation.id == investigation_id)
    inv = (await db.execute(stmt)).scalar_one_or_none()
    if inv is None or inv.owner_user_id != current_user.id:
        raise NotFoundError("Investigation not found")
    return InvestigateResponse(**inv.result_json)


@router.post("/{investigation_id}/cancel")
async def cancel_investigation(
    investigation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict:
    stmt = select(Investigation).where(Investigation.id == investigation_id)
    inv = (await db.execute(stmt)).scalar_one_or_none()
    if inv is None or inv.owner_user_id != current_user.id:
        raise NotFoundError("Investigation not found")

    inv.cancelled = True
    note = "Cancellation recorded."
    if inv.status in ("pending", "queued"):
        inv.status = "cancelled"
        inv.completed_at = datetime.now(timezone.utc)
        if isinstance(inv.result_json, dict):
            updated = dict(inv.result_json)
            updated["status"] = "cancelled"
            inv.result_json = updated
        note = "Queued investigation cancelled."
    elif inv.status == "running":
        note = "Cancellation requested; currently executing step may finish before halting."
    elif inv.status == "completed":
        note = "Investigation already completed before cancellation."

    await db.flush()
    return {
        "success": True,
        "investigation_id": inv.id,
        "status": inv.status,
        "cancelled": inv.cancelled,
        "cancellation_note": note,
    }
