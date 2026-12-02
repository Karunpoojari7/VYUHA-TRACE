"""Explainable evidence-quality assessment without invented numerical certainty."""

from pydantic import BaseModel, Field

from app.core.findings import ConfidenceLevel, IntelligenceFinding, VerificationStatus


class EvidenceQualityReport(BaseModel):
    assessable: bool
    assessment_label: str
    overall_confidence: ConfidenceLevel
    verified_count: int
    unverified_count: int
    inconclusive_count: int
    conflicting_count: int
    independent_sources: int
    timestamp_coverage_note: str
    factors: list[str] = Field(default_factory=list)


def assess_evidence_quality(findings: list[IntelligenceFinding]) -> EvidenceQualityReport:
    """Assess evidence quality deterministically and explain every contributing factor."""
    if not findings:
        return EvidenceQualityReport(
            assessable=False,
            assessment_label="Insufficient evidence — confidence cannot be assessed",
            overall_confidence=ConfidenceLevel.UNVERIFIED,
            verified_count=0,
            unverified_count=0,
            inconclusive_count=0,
            conflicting_count=0,
            independent_sources=0,
            timestamp_coverage_note="No findings available.",
            factors=["No collected findings were supplied for quality assessment."],
        )

    verified = sum(1 for f in findings if f.verification_status == VerificationStatus.VERIFIED)
    unverified = sum(1 for f in findings if f.verification_status == VerificationStatus.UNVERIFIED)
    inconclusive = sum(1 for f in findings if f.verification_status == VerificationStatus.PARTIAL)
    conflicting = sum(1 for f in findings if f.verification_status == VerificationStatus.DISPUTED)
    sources = len({f.source_name for f in findings})
    with_observed = sum(1 for f in findings if f.observed_at is not None)

    factors: list[str] = [
        f"{verified} verified, {inconclusive} inconclusive, {unverified} unverified, and {conflicting} conflicting finding(s).",
        f"Evidence spans {sources} distinct source(s).",
    ]
    if sources >= 2 and verified >= 1:
        factors.append("Multiple independent sources provide partial corroboration.")
    if conflicting > 0:
        factors.append("Conflicting observations reduce overall reliability.")
    if with_observed == 0:
        factors.append("No primary observation timestamps (observed_at) recorded; only collection timestamps exist.")

    if conflicting > 0 and verified == 0:
        overall = ConfidenceLevel.LOW
    elif verified >= 2 and sources >= 2 and conflicting == 0:
        overall = ConfidenceLevel.HIGH
    elif verified >= 1:
        overall = ConfidenceLevel.MEDIUM
    else:
        overall = ConfidenceLevel.LOW

    return EvidenceQualityReport(
        assessable=True,
        assessment_label=f"Assessed ({overall.value})",
        overall_confidence=overall,
        verified_count=verified,
        unverified_count=unverified,
        inconclusive_count=inconclusive,
        conflicting_count=conflicting,
        independent_sources=sources,
        timestamp_coverage_note=f"{with_observed}/{len(findings)} findings include observation timestamps.",
        factors=factors,
    )
