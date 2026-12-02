"""Celery background worker task for asynchronous unified investigations."""

import asyncio
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select

from app.core.correlation import correlate_findings
from app.core.findings import ConfidenceLevel, FindingType, IntelligenceFinding, VerificationStatus
from app.core.security import decrypt_sensitive
from app.core.sync_database import get_sync_db
from app.models.investigation import Investigation
from app.services.ai.analysis import analyze_intelligence
from app.services.ai.schemas import AIAnalyzeRequest
from app.services.identity.validators import (
    analyze_email,
    analyze_imei,
    analyze_ip,
    analyze_phone,
    normalize_username,
)
from app.services.location.models import LocationEvent
from app.services.osint.job_manager import execute_providers_isolated, get_providers_for_query
from app.workers.celery_app import celery_app


@celery_app.task(name="investigate.run_investigation", bind=True)
def run_investigation_task(
    self: Any,
    investigation_id: str,
    requested_services: list[str],
    options: dict[str, Any],
) -> dict[str, Any]:
    """Execute a queued unified investigation in a Celery worker using sync SQLAlchemy."""
    with get_sync_db() as db:
        inv = db.execute(
            select(Investigation).where(Investigation.id == investigation_id)
        ).scalar_one_or_none()
        if inv is None:
            return {"status": "not_found", "investigation_id": investigation_id}
        if inv.cancelled:
            inv.status = "cancelled"
            inv.completed_at = datetime.now(timezone.utc)
            return {"status": "cancelled", "investigation_id": investigation_id}

        inv.status = "running"
        db.flush()
        input_type = inv.input_type
        raw_value = decrypt_sensitive(inv.normalized_input_encrypted)
        owner_id = inv.owner_user_id

    requested = set(requested_services)
    service_statuses: dict[str, dict[str, Any]] = {}
    all_findings: list[IntelligenceFinding] = []
    identity_data: dict[str, Any] = {}
    osint_data: dict[str, Any] = {"findings": [], "sources": []}
    location_data: dict[str, Any] = {
        "available": False,
        "precision": "none",
        "reason": "No authorized GPS evidence available.",
    }
    ai_data: dict[str, Any] = {"summary": "", "confidence": "unverified", "limitations": []}

    # 1. Identity
    if "identity" in requested and input_type in ("phone", "email", "username", "ip", "imei"):
        try:
            if input_type == "phone":
                meta = analyze_phone(raw_value)
            elif input_type == "email":
                meta = analyze_email(raw_value, check_dns=bool(options.get("include_public_sources", True)))
            elif input_type == "username":
                meta = normalize_username(raw_value)
            elif input_type == "ip":
                meta = analyze_ip(raw_value)
            else:
                meta = analyze_imei(raw_value)

            is_valid = bool(meta.get("is_valid"))
            f = IntelligenceFinding(
                finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
                source_name=f"identity_{input_type}",
                source_reference=f"{input_type}:{meta.get('normalized', raw_value)}",
                verification_status=VerificationStatus.VERIFIED if is_valid else VerificationStatus.UNVERIFIED,
                confidence_level=ConfidenceLevel.HIGH if is_valid else ConfidenceLevel.LOW,
                data=meta,
                service_origin="identity",
                investigation_id=investigation_id,
            )
            identity_data = {
                "success": True,
                "identifier_type": input_type,
                "normalized_value": meta.get("normalized", raw_value),
                "is_valid": is_valid,
                "metadata": meta,
                "findings": [f.model_dump(mode="json")],
                "limitations": [],
            }
            all_findings.append(f)
            service_statuses["identity"] = {"status": "completed", "finding_count": 1}
        except Exception as exc:
            service_statuses["identity"] = {"status": "failed", "error": str(exc)}

    # 2. OSINT
    if (
        "osint" in requested
        and options.get("include_public_sources", True)
        and input_type in ("domain", "username", "email", "ip")
    ):
        try:
            providers = get_providers_for_query(input_type)
            osint_findings, errors = asyncio.run(
                execute_providers_isolated(input_type, raw_value, providers)
            )
            for f in osint_findings:
                f.service_origin = "osint"
                f.investigation_id = investigation_id
            all_findings.extend(osint_findings)
            osint_data = {
                "status": "completed" if osint_findings or not errors else "failed",
                "findings": [f.model_dump(mode="json") for f in osint_findings],
                "sources": sorted({f.source_name for f in osint_findings}),
                "provider_errors": errors or None,
            }
            service_statuses["osint"] = {
                "status": "completed" if osint_findings or not errors else "failed",
                "finding_count": len(osint_findings),
                "error_count": len(errors),
            }
        except Exception as exc:
            service_statuses["osint"] = {"status": "failed", "error": str(exc)}

    # 3. Location
    if "location" in requested:
        if input_type in ("phone", "imei"):
            location_data = {
                "available": False,
                "precision": "none",
                "reason": f"{input_type.upper()} identifiers cannot independently reveal GPS location.",
            }
            service_statuses["location"] = {"status": "skipped", "reason": "Inapplicable identifier"}
        elif options.get("include_authorized_location"):
            with get_sync_db() as db:
                latest = (
                    db.execute(
                        select(LocationEvent)
                        .where(LocationEvent.user_id == owner_id)
                        .order_by(LocationEvent.captured_at.desc())
                        .limit(1)
                    )
                ).scalar_one_or_none()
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
        else:
            service_statuses["location"] = {"status": "skipped", "reason": "Not requested"}

    # 4. Deterministic Correlation
    correlations = correlate_findings(all_findings, investigation_id)

    # 5. AI Orchestration
    if "ai" in requested and options.get("generate_ai_report", True):
        try:
            ai_res = asyncio.run(
                analyze_intelligence(
                    AIAnalyzeRequest(
                        investigation_id=investigation_id,
                        identifiers_analyzed=[{"type": input_type, "value": "[PROTECTED]"}],
                        findings=[*all_findings, *correlations],
                        location_context=location_data,
                    )
                )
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

    statuses_vals = [v.get("status") for v in service_statuses.values() if v.get("status") != "skipped"]
    if statuses_vals and all(s == "failed" for s in statuses_vals):
        final_status = "failed"
    elif any(s == "failed" for s in statuses_vals):
        final_status = "partially_completed"
    else:
        final_status = "completed"

    now_utc = datetime.now(timezone.utc)
    with get_sync_db() as db:
        inv = db.execute(select(Investigation).where(Investigation.id == investigation_id)).scalar_one()
        if inv.cancelled:
            final_status = "cancelled"
        inv.status = final_status
        inv.completed_at = now_utc
        inv.result_json = {
            "success": final_status != "failed",
            "investigation_id": investigation_id,
            "status": final_status,
            "input_type": input_type,
            "enabled_services": sorted(requested),
            "service_statuses": service_statuses,
            "created_at": inv.created_at.isoformat(),
            "completed_at": now_utc.isoformat(),
            "identity": identity_data,
            "osint": osint_data,
            "correlations": [c.model_dump(mode="json") for c in correlations],
            "location": location_data,
            "ai_analysis": ai_data,
        }
    return {"status": final_status, "investigation_id": investigation_id}
