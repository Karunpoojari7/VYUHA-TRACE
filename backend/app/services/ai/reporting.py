"""Structured intelligence report builder."""

import uuid
from typing import Any

from app.services.ai.analysis import analyze_intelligence
from app.services.ai.ollama_client import OllamaClient
from app.services.ai.schemas import AIReportRequest, AIReportResponse


async def build_structured_report(
    payload: AIReportRequest,
    ollama: OllamaClient | None = None,
) -> AIReportResponse:
    """Build a complete, evidence-traceable intelligence report."""
    analysis = await analyze_intelligence(payload, ollama=ollama)
    source_refs = sorted({f.source_reference for f in payload.findings})

    location_assessment: dict[str, Any] = payload.location_context or {
        "available": False,
        "precision": "none",
        "reason": "No authorized GPS or geospatial evidence supplied.",
    }

    recommended_steps = [
        "Verify all UNVERIFIED or PARTIAL findings against primary authoritative sources.",
        "Obtain explicit user consent before collecting or correlating precise device GPS data.",
    ]
    if analysis.conflicts_detected:
        recommended_steps.append("Resolve conflicting source reports before drawing conclusions.")

    return AIReportResponse(
        report_id=str(uuid.uuid4()),
        investigation_id=payload.investigation_id,
        title=payload.title,
        investigation_summary=analysis.summary,
        identifiers_analyzed=payload.identifiers_analyzed,
        findings=payload.findings,
        source_references=source_refs,
        location_assessment=location_assessment,
        confidence=analysis.confidence,
        confidence_explanation=analysis.confidence_explanation,
        conflicting_information=analysis.conflicts_detected,
        limitations=analysis.limitations,
        recommended_steps=recommended_steps,
        ollama_used=analysis.ollama_used,
        model_name=analysis.model_name,
    )
