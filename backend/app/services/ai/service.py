"""AI Service orchestration, persistence, and audit logging."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.findings import IntelligenceFinding
from app.models.investigation import Investigation
from app.repositories.audit_repository import AuditRepository
from app.services.osint.models import IntelligenceResult, OsintJob
from app.services.osint.service import _to_finding
from app.services.ai.analysis import analyze_intelligence, answer_investigation_question
from app.services.ai.models import AIReport
from app.services.ai.ollama_client import OllamaClient
from app.services.ai.provider import BaseAIProvider
from app.services.ai.reporting import build_structured_report
from app.services.ai.schemas import (
    AIAnalysisResult,
    AIAnalyzeRequest,
    AIAskRequest,
    AIAskResponse,
    AIReportRequest,
    AIReportResponse,
)


class AIService:
    def __init__(self, db: AsyncSession, ollama: BaseAIProvider | None = None) -> None:
        self.db = db
        self.ollama = ollama or OllamaClient()
        self.audit = AuditRepository(db)

    async def status(self) -> dict:
        return await self.ollama.check_status()

    async def analyze(self, *, user_id: str, user_role: str, payload: AIAnalyzeRequest) -> AIAnalysisResult:
        result = await analyze_intelligence(payload, ollama=self.ollama)
        await self.audit.append(
            event_type="ai_analysis_executed",
            action="ai_analyze",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            details={"ollama_used": result.ollama_used, "confidence": result.confidence.value},
        )
        return result

    async def generate_report(
        self, *, user_id: str, user_role: str, payload: AIReportRequest
    ) -> AIReportResponse:
        report = await build_structured_report(payload, ollama=self.ollama)
        record = AIReport(
            id=report.report_id,
            owner_user_id=user_id,
            investigation_id=report.investigation_id,
            model_name=report.model_name,
            confidence_level=report.confidence.value,
            summary=report.investigation_summary,
            report_json=report.model_dump(mode="json"),
        )
        self.db.add(record)
        await self.db.flush()

        await self.audit.append(
            event_type="ai_report_generated",
            action="generate_report",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="ai_report",
            resource_id=record.id,
            details={"ollama_used": report.ollama_used, "confidence": report.confidence.value},
        )
        return report

    async def list_reports(self, *, user_id: str, limit: int = 25) -> list[AIReportResponse]:
        stmt = (
            select(AIReport)
            .where(AIReport.owner_user_id == user_id)
            .order_by(AIReport.created_at.desc())
            .limit(limit)
        )
        rows = list((await self.db.execute(stmt)).scalars().all())
        return [AIReportResponse(**r.report_json) for r in rows]

    async def ask(
        self, *, user_id: str, user_role: str, payload: AIAskRequest
    ) -> AIAskResponse:
        findings = list(payload.findings)
        location_ctx = payload.location_context

        if payload.investigation_id:
            stmt = select(Investigation).where(Investigation.id == payload.investigation_id)
            inv = (await self.db.execute(stmt)).scalar_one_or_none()
            if inv is not None:
                if inv.owner_user_id != user_id:
                    raise NotFoundError("Investigation not found")
                if not findings and isinstance(inv.result_json, dict):
                    id_f = inv.result_json.get("identity", {}).get("findings", [])
                    osint_f = inv.result_json.get("osint", {}).get("findings", [])
                    corr_f = inv.result_json.get("correlations", [])
                    findings = [IntelligenceFinding(**x) for x in [*id_f, *osint_f, *corr_f]]
                if location_ctx is None and isinstance(inv.result_json, dict):
                    location_ctx = inv.result_json.get("location")
            else:
                ostmt = select(OsintJob).where(OsintJob.id == payload.investigation_id)
                job = (await self.db.execute(ostmt)).scalar_one_or_none()
                if job is None or job.requesting_user_id != user_id:
                    raise NotFoundError("Investigation not found")
                if not findings:
                    fstmt = select(IntelligenceResult).where(
                        IntelligenceResult.osint_job_id == job.id
                    )
                    frows = list((await self.db.execute(fstmt)).scalars().all())
                    findings = [_to_finding(r) for r in frows]

        res = await answer_investigation_question(
            AIAskRequest(
                investigation_id=payload.investigation_id,
                question=payload.question,
                findings=findings,
                location_context=location_ctx,
            ),
            ollama=self.ollama,
        )
        await self.audit.append(
            event_type="ai_question_answered",
            action="ai_ask",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="investigation",
            resource_id=payload.investigation_id,
            details={"ollama_used": res.ollama_used, "cited_count": len(res.cited_finding_ids)},
        )
        return res
