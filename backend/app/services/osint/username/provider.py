"""Controlled public username OSINT provider using SSRF-safe HTTP client."""

from app.core.exceptions import ValidationError
from app.core.findings import ConfidenceLevel, FindingType, IntelligenceFinding, VerificationStatus
from app.services.identity.providers.username_probe import DEFAULT_PLATFORM_ALLOWLIST
from app.services.identity.validators import normalize_username
from app.services.osint.providers.base import BaseOSINTProvider, ProviderExecutionResult
from app.utils.ssrf_client import safe_http_get

_ALLOWED_PLATFORM_DOMAINS = ["github.com", "gitlab.com", "www.reddit.com", "dev.to"]


class UsernameOSINTProvider(BaseOSINTProvider):
    provider_name = "controlled_username_osint"
    version = "1.0.0"
    supported_query_types = frozenset({"username"})
    timeout_seconds = 6.0

    def validate_input(self, query_type: str, value: str) -> str:
        norm = normalize_username(value)
        if not norm["is_valid"]:
            raise ValidationError(f"Invalid username: {value!r}")
        return norm["normalized"]

    async def execute(self, query_type: str, normalized_value: str) -> ProviderExecutionResult:
        findings: list[IntelligenceFinding] = []
        errors: list[str] = []

        for platform, template in DEFAULT_PLATFORM_ALLOWLIST.items():
            url = template.format(username=normalized_value)
            try:
                resp = await safe_http_get(
                    url,
                    allowed_domains=_ALLOWED_PLATFORM_DOMAINS,
                    timeout_seconds=self.timeout_seconds,
                )
                if resp.status_code == 200:
                    status = "found"
                    conf = ConfidenceLevel.MEDIUM
                    ver = VerificationStatus.PARTIAL
                elif resp.status_code == 404:
                    status = "not_found"
                    conf = ConfidenceLevel.HIGH
                    ver = VerificationStatus.VERIFIED
                elif resp.status_code in (403, 429):
                    status = "rate_limited"
                    conf = ConfidenceLevel.UNVERIFIED
                    ver = VerificationStatus.UNVERIFIED
                else:
                    status = "inconclusive"
                    conf = ConfidenceLevel.LOW
                    ver = VerificationStatus.UNVERIFIED

                findings.append(
                    IntelligenceFinding(
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name=f"osint_username_{platform}",
                        source_reference=url,
                        verification_status=ver,
                        confidence_level=conf,
                        data={
                            "platform": platform,
                            "username": normalized_value,
                            "status": status,
                            "http_status": resp.status_code,
                        },
                        limitations=["Public handle match does not prove identity ownership."],
                    )
                )
            except Exception as exc:
                errors.append(f"{platform}: {type(exc).__name__}")

        return ProviderExecutionResult(
            provider_name=self.provider_name,
            version=self.version,
            success=len(findings) > 0,
            findings=findings,
            error="; ".join(errors) if errors and not findings else None,
            metadata={"partial_errors": errors} if errors else {},
        )
