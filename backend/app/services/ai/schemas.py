"""AI Service Pydantic v2 schemas."""

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

from app.core.findings import ConfidenceLevel, IntelligenceFinding
from app.services.ai.quality import EvidenceQualityReport


class AIAnalyzeRequest(BaseModel):
    investigation_id: str | None = None
    identifiers_analyzed: list[dict[str, str]] = Field(default_factory=list)
    findings: list[IntelligenceFinding] = Field(default_factory=list)
    location_context: dict[str, Any] | None = None


class AIAnalysisResult(BaseModel):
    summary: str
    confidence: ConfidenceLevel
    confidence_explanation: str
    supported_claims: list[dict[str, Any]] = Field(default_factory=list)
    rejected_claims: list[str] = Field(default_factory=list)
    conflicts_detected: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    ollama_used: bool = False
    model_name: str
    evidence_quality: EvidenceQualityReport | None = None


class AIAskRequest(BaseModel):
    investigation_id: str | None = None
    question: str = Field(min_length=3, max_length=500)
    findings: list[IntelligenceFinding] = Field(default_factory=list)
    location_context: dict[str, Any] | None = None


class AIAskResponse(BaseModel):
    question: str
    answer: str
    cited_finding_ids: list[str] = Field(default_factory=list)
    unverified_hypotheses: list[str] = Field(default_factory=list)
    confidence: ConfidenceLevel
    evidence_quality: EvidenceQualityReport
    limitations: list[str] = Field(default_factory=list)
    ollama_used: bool = False
    model_name: str


class AIReportRequest(AIAnalyzeRequest):
    title: str = Field(default="VYUHA TRACE Intelligence Report", max_length=200)


class AIReportResponse(BaseModel):
    report_id: str
    investigation_id: str | None = None
    title: str
    investigation_summary: str
    identifiers_analyzed: list[dict[str, str]]
    findings: list[IntelligenceFinding]
    source_references: list[str]
    location_assessment: dict[str, Any]
    confidence: ConfidenceLevel
    confidence_explanation: str
    conflicting_information: list[str]
    limitations: list[str]
    recommended_steps: list[str]
    ollama_used: bool
    model_name: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
