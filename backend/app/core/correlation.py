"""Deterministic, evidence-grounded cross-service correlation engine."""

from app.core.findings import (
    ConfidenceLevel,
    FindingType,
    IntelligenceFinding,
    VerificationStatus,
)


def correlate_findings(
    findings: list[IntelligenceFinding],
    investigation_id: str,
) -> list[IntelligenceFinding]:
    """Generate derived correlation findings strictly from existing primary findings.

    Never overwrites original findings and never infers personal identity ownership.
    """
    correlations: list[IntelligenceFinding] = []
    if not findings:
        return correlations

    dns_findings = [f for f in findings if "dns" in f.source_name.lower()]
    rdap_domain_findings = [f for f in findings if f.source_name == "rdap_org"]
    ct_findings = [f for f in findings if f.source_name == "crt_sh_ct_logs"]
    ip_findings = [f for f in findings if "ip" in f.source_name.lower() or f.source_name == "maxmind_geolite2"]
    username_findings = [f for f in findings if "username" in f.source_name.lower()]

    # 1. Domain + DNS + Certificate Transparency correlation
    if dns_findings and (rdap_domain_findings or ct_findings):
        supporting = [f.finding_id for f in [*dns_findings, *rdap_domain_findings, *ct_findings]]
        correlations.append(
            IntelligenceFinding(
                finding_type=FindingType.DERIVED_CONCLUSION,
                source_name="vyuha_correlation_engine",
                source_reference=f"correlation:domain_infrastructure:{investigation_id}",
                verification_status=VerificationStatus.PARTIAL,
                confidence_level=ConfidenceLevel.MEDIUM,
                service_origin="correlation",
                investigation_id=investigation_id,
                supporting_finding_ids=supporting,
                data={
                    "correlation_type": "domain_dns_and_certificate_posture",
                    "methodology": "Cross-referenced DNS resolver records with RDAP/Certificate Transparency logs.",
                    "supporting_count": len(supporting),
                },
                limitations=[
                    "Derived correlation only; shared DNS or certificate records do not prove organizational ownership.",
                ],
            )
        )

    # 2. Email + Domain DNS (MX/SPF/DMARC) correlation
    email_dns = [
        f for f in findings
        if f.source_name in ("email_validator_dnspython", "email_domain_osint")
    ]
    if len(email_dns) >= 2:
        supporting = [f.finding_id for f in email_dns]
        correlations.append(
            IntelligenceFinding(
                finding_type=FindingType.DERIVED_CONCLUSION,
                source_name="vyuha_correlation_engine",
                source_reference=f"correlation:email_domain_posture:{investigation_id}",
                verification_status=VerificationStatus.VERIFIED,
                confidence_level=ConfidenceLevel.HIGH,
                service_origin="correlation",
                investigation_id=investigation_id,
                supporting_finding_ids=supporting,
                data={
                    "correlation_type": "email_domain_mail_posture",
                    "methodology": "Cross-referenced email syntax validation with domain MX/SPF/DMARC records.",
                    "supporting_count": len(supporting),
                },
                limitations=[
                    "Validates domain mail infrastructure only; does not verify mailbox existence or owner identity.",
                ],
            )
        )

    # 3. IP + RDAP / GeoIP correlation
    if len(ip_findings) >= 2:
        supporting = [f.finding_id for f in ip_findings]
        correlations.append(
            IntelligenceFinding(
                finding_type=FindingType.DERIVED_CONCLUSION,
                source_name="vyuha_correlation_engine",
                source_reference=f"correlation:ip_network_geo:{investigation_id}",
                verification_status=VerificationStatus.PARTIAL,
                confidence_level=ConfidenceLevel.MEDIUM,
                service_origin="correlation",
                investigation_id=investigation_id,
                supporting_finding_ids=supporting,
                data={
                    "correlation_type": "ip_classification_and_network_allocation",
                    "methodology": "Combined IPv4/IPv6 network classification with RDAP allocation and optional GeoIP.",
                    "supporting_count": len(supporting),
                },
                limitations=[
                    "IP allocation and GeoIP data reflect network routing/ISP blocks, not exact physical person location.",
                ],
            )
        )

    # 4. Public username multi-platform observation summary
    found_usernames = [
        f for f in username_findings if f.data.get("status") == "found"
    ]
    if len(found_usernames) >= 2:
        supporting = [f.finding_id for f in found_usernames]
        correlations.append(
            IntelligenceFinding(
                finding_type=FindingType.DERIVED_CONCLUSION,
                source_name="vyuha_correlation_engine",
                source_reference=f"correlation:username_observations:{investigation_id}",
                verification_status=VerificationStatus.UNVERIFIED,
                confidence_level=ConfidenceLevel.LOW,
                service_origin="correlation",
                investigation_id=investigation_id,
                supporting_finding_ids=supporting,
                data={
                    "correlation_type": "multi_platform_public_handle_presence",
                    "platforms": [f.data.get("platform") for f in found_usernames],
                    "methodology": "Aggregated HTTP 200 public handle responses across allowlisted platforms.",
                },
                limitations=[
                    "Identical usernames across platforms may belong to completely different individuals; never treat as proof of shared ownership.",
                ],
            )
        )

    return correlations
