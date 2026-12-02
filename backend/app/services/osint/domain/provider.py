"""Domain intelligence provider using public RDAP and Certificate Transparency (crt.sh)."""

import json
from typing import Any

from app.core.exceptions import ValidationError
from app.core.findings import ConfidenceLevel, FindingType, IntelligenceFinding, VerificationStatus
from app.services.osint.providers.base import BaseOSINTProvider, ProviderExecutionResult
from app.utils.ssrf_client import safe_http_get


class DomainProvider(BaseOSINTProvider):
    provider_name = "rdap_and_ct_domain"
    version = "1.0.0"
    supported_query_types = frozenset({"domain"})
    timeout_seconds = 10.0

    def validate_input(self, query_type: str, value: str) -> str:
        domain = value.strip().lower().rstrip(".")
        if not domain or "." not in domain or " " in domain:
            raise ValidationError(f"Invalid domain: {value!r}")
        return domain

    async def execute(self, query_type: str, normalized_value: str) -> ProviderExecutionResult:
        findings: list[IntelligenceFinding] = []
        errors: list[str] = []

        # 1. Public RDAP lookup
        rdap_url = f"https://rdap.org/domain/{normalized_value}"
        try:
            resp = await safe_http_get(
                rdap_url,
                allowed_domains=["rdap.org"],
                timeout_seconds=self.timeout_seconds,
            )
            if resp.status_code == 200:
                rdap_data = json.loads(resp.text)
                nameservers = [
                    ns.get("ldhName") for ns in rdap_data.get("nameservers", []) if isinstance(ns, dict)
                ]
                findings.append(
                    IntelligenceFinding(
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name="rdap_org",
                        source_reference=rdap_url,
                        verification_status=VerificationStatus.VERIFIED,
                        confidence_level=ConfidenceLevel.HIGH,
                        data={
                            "domain": normalized_value,
                            "ldh_name": rdap_data.get("ldhName"),
                            "status": rdap_data.get("status", []),
                            "nameservers": nameservers,
                            "events": rdap_data.get("events", []),
                        },
                        limitations=["RDAP registration metadata is public registry data."],
                    )
                )
            else:
                errors.append(f"RDAP HTTP {resp.status_code}")
        except Exception as exc:
            errors.append(f"RDAP error: {type(exc).__name__}")

        # 2. Certificate Transparency lookup via crt.sh
        ct_url = f"https://crt.sh/?q={normalized_value}&output=json"
        try:
            ct_resp = await safe_http_get(
                ct_url,
                allowed_domains=["crt.sh"],
                timeout_seconds=self.timeout_seconds,
            )
            if ct_resp.status_code == 200:
                entries: list[dict[str, Any]] = json.loads(ct_resp.text)
                subdomains = sorted(
                    {
                        name.strip().lower()
                        for entry in entries[:100]
                        for name in str(entry.get("name_value", "")).splitlines()
                        if name.strip()
                    }
                )
                findings.append(
                    IntelligenceFinding(
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name="crt_sh_ct_logs",
                        source_reference=ct_url,
                        verification_status=VerificationStatus.VERIFIED,
                        confidence_level=ConfidenceLevel.HIGH,
                        data={
                            "domain": normalized_value,
                            "certificate_count": len(entries),
                            "observed_names_sample": subdomains[:50],
                        },
                        limitations=[
                            "Certificate Transparency logs reflect historical and active certificates."
                        ],
                    )
                )
            else:
                errors.append(f"crt.sh HTTP {ct_resp.status_code}")
        except Exception as exc:
            errors.append(f"crt.sh error: {type(exc).__name__}")

        return ProviderExecutionResult(
            provider_name=self.provider_name,
            version=self.version,
            success=len(findings) > 0,
            findings=findings,
            error="; ".join(errors) if errors and not findings else None,
            metadata={"partial_errors": errors} if errors else {},
        )
