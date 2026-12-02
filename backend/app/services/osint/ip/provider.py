"""IP OSINT provider using IP classification, optional GeoIP, and public RDAP."""

import json

from app.core.exceptions import ValidationError
from app.core.findings import ConfidenceLevel, FindingType, IntelligenceFinding, VerificationStatus
from app.services.identity.service import _lookup_geoip_if_available
from app.services.identity.validators import analyze_ip
from app.services.osint.providers.base import BaseOSINTProvider, ProviderExecutionResult
from app.utils.ssrf_client import safe_http_get


class IPOSINTProvider(BaseOSINTProvider):
    provider_name = "ip_rdap_geoip"
    version = "1.0.0"
    supported_query_types = frozenset({"ip"})
    timeout_seconds = 8.0

    def validate_input(self, query_type: str, value: str) -> str:
        res = analyze_ip(value)
        if not res["is_valid"]:
            raise ValidationError(f"Invalid IP address: {value!r}")
        return res["normalized"]

    async def execute(self, query_type: str, normalized_value: str) -> ProviderExecutionResult:
        classification = analyze_ip(normalized_value)
        findings: list[IntelligenceFinding] = [
            IntelligenceFinding(
                finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
                source_name="ip_classification",
                source_reference=f"ip:{normalized_value}",
                verification_status=VerificationStatus.VERIFIED,
                confidence_level=ConfidenceLevel.HIGH,
                data=classification,
                limitations=["IP geolocation is approximate and never represents exact person location."],
            )
        ]

        if not classification.get("is_public"):
            return ProviderExecutionResult(
                provider_name=self.provider_name,
                version=self.version,
                success=True,
                findings=findings,
            )

        geo = _lookup_geoip_if_available(normalized_value)
        if geo is not None:
            findings.append(
                IntelligenceFinding(
                    finding_type=FindingType.PROVIDER_REPORTED_INFO,
                    source_name="maxmind_geolite2",
                    source_reference=f"geoip:{normalized_value}",
                    verification_status=VerificationStatus.PARTIAL,
                    confidence_level=ConfidenceLevel.MEDIUM,
                    data=geo,
                    limitations=["Approximate city/region IP geolocation only."],
                )
            )

        rdap_url = f"https://rdap.org/ip/{normalized_value}"
        try:
            resp = await safe_http_get(
                rdap_url,
                allowed_domains=["rdap.org"],
                timeout_seconds=self.timeout_seconds,
            )
            if resp.status_code == 200:
                rdap = json.loads(resp.text)
                findings.append(
                    IntelligenceFinding(
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name="rdap_ip",
                        source_reference=rdap_url,
                        verification_status=VerificationStatus.VERIFIED,
                        confidence_level=ConfidenceLevel.HIGH,
                        data={
                            "handle": rdap.get("handle"),
                            "name": rdap.get("name"),
                            "country": rdap.get("country"),
                            "start_address": rdap.get("startAddress"),
                            "end_address": rdap.get("endAddress"),
                            "type": rdap.get("type"),
                        },
                        limitations=["RDAP IP block registration metadata reflects ISP/ASN allocation."],
                    )
                )
        except Exception:
            pass

        return ProviderExecutionResult(
            provider_name=self.provider_name,
            version=self.version,
            success=True,
            findings=findings,
        )
