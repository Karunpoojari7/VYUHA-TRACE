"""Email OSINT provider (syntax, domain extraction, MX/SPF/DMARC — never credentials)."""

import asyncio
import os

from app.core.exceptions import ValidationError
from app.core.findings import ConfidenceLevel, FindingType, IntelligenceFinding, VerificationStatus
from app.services.identity.validators import analyze_email
from app.services.osint.providers.base import BaseOSINTProvider, ProviderExecutionResult


class EmailOSINTProvider(BaseOSINTProvider):
    provider_name = "email_domain_osint"
    version = "1.0.0"
    supported_query_types = frozenset({"email"})
    timeout_seconds = 6.0

    def validate_input(self, query_type: str, value: str) -> str:
        res = analyze_email(value, check_dns=False)
        if not res["is_valid"]:
            raise ValidationError(f"Invalid email address: {value!r}")
        return res["normalized"]

    async def execute(self, query_type: str, normalized_value: str) -> ProviderExecutionResult:
        try:
            meta = await asyncio.to_thread(analyze_email, normalized_value, True)
            finding = IntelligenceFinding(
                finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
                source_name=self.provider_name,
                source_reference=f"email_dns:{meta.get('domain')}",
                verification_status=VerificationStatus.VERIFIED,
                confidence_level=ConfidenceLevel.HIGH,
                data={
                    "domain": meta.get("domain"),
                    "dns": meta.get("dns"),
                },
                limitations=[
                    "Inspects public DNS records (MX/SPF/DMARC) only; never accesses mailboxes or credentials."
                ],
            )
            findings = [finding]
            if not os.getenv("HIBP_API_KEY"):
                findings.append(
                    IntelligenceFinding(
                        key="email_hibp",
                        label="Public Breach Exposure (HIBP)",
                        value="unavailable",
                        verification="unavailable",
                        confidence=0.0,
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name="hibp_breach_check",
                        source_reference="https://haveibeenpwned.com/api/v3",
                        verification_status=VerificationStatus.UNAVAILABLE,
                        confidence_level=ConfidenceLevel.UNVERIFIED,
                        data={
                            "status": "unavailable",
                            "reason": "HIBP_API_KEY not configured (Have I Been Pwned v3 requires a paid API key).",
                        },
                        evidence="HIBP_API_KEY absent",
                        limitations=["Public breach exposure check unavailable without HIBP_API_KEY."],
                    )
                )
            findings.append(
                IntelligenceFinding(
                    key="email_mailbox",
                    label="Mailbox Existence Check",
                    value="unavailable",
                    verification="unavailable",
                    confidence=0.0,
                    finding_type=FindingType.PROVIDER_REPORTED_INFO,
                    source_name="mailbox_existence",
                    source_reference="smtp_vrfy_disabled",
                    verification_status=VerificationStatus.UNAVAILABLE,
                    confidence_level=ConfidenceLevel.UNVERIFIED,
                    data={
                        "status": "unavailable",
                        "reason": "Mailbox existence / SMTP VRFY probing is not performed (unreliable and often blocked).",
                    },
                    evidence="Active SMTP mailbox probing disabled",
                    limitations=["Does not verify whether an individual mailbox exists or accept-all status."],
                )
            )
            return ProviderExecutionResult(
                provider_name=self.provider_name,
                version=self.version,
                success=True,
                findings=findings,
            )
        except Exception as exc:
            return ProviderExecutionResult(
                provider_name=self.provider_name,
                version=self.version,
                success=False,
                error=f"Email OSINT failed: {type(exc).__name__}: {exc}",
            )
