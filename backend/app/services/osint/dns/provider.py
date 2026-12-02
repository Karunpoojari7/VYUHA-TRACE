"""DNS intelligence provider using dnspython."""

import asyncio
from datetime import datetime, timezone
from typing import Any

import dns.exception
import dns.resolver

from app.core.exceptions import ValidationError
from app.core.findings import ConfidenceLevel, FindingType, IntelligenceFinding, VerificationStatus
from app.services.osint.providers.base import BaseOSINTProvider, ProviderExecutionResult


def _resolve_all_dns(domain: str, timeout: float) -> dict[str, Any]:
    resolver = dns.resolver.Resolver()
    resolver.lifetime = timeout
    resolver.timeout = min(timeout, 3.0)

    record_types = ["A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA"]
    records: dict[str, list[Any]] = {}
    errors: dict[str, str] = {}

    for rtype in record_types:
        try:
            answers = resolver.resolve(domain, rtype)
            if rtype == "MX":
                records[rtype] = [
                    {"preference": int(r.preference), "exchange": str(r.exchange).rstrip(".")}
                    for r in answers
                ]
            elif rtype == "TXT":
                records[rtype] = [
                    "".join(s.decode("utf-8", errors="replace") for s in r.strings) for r in answers
                ]
            elif rtype == "SOA":
                records[rtype] = [
                    {
                        "mname": str(r.mname).rstrip("."),
                        "rname": str(r.rname).rstrip("."),
                        "serial": int(r.serial),
                    }
                    for r in answers
                ]
            else:
                records[rtype] = [str(r).rstrip(".") for r in answers]
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
            records[rtype] = []
        except dns.exception.DNSException as exc:
            records[rtype] = []
            errors[rtype] = type(exc).__name__

    spf = [t for t in records.get("TXT", []) if t.lower().startswith("v=spf1")]
    dmarc: list[str] = []
    try:
        dmarc_ans = resolver.resolve(f"_dmarc.{domain}", "TXT")
        dmarc = [
            "".join(s.decode("utf-8", errors="replace") for s in r.strings)
            for r in dmarc_ans
        ]
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.DNSException):
        pass

    return {
        "domain": domain,
        "records": records,
        "spf": spf,
        "dmarc": dmarc,
        "errors": errors,
        "queried_at": datetime.now(timezone.utc).isoformat(),
    }


class DNSProvider(BaseOSINTProvider):
    provider_name = "dnspython_resolver"
    version = "1.0.0"
    supported_query_types = frozenset({"domain"})
    timeout_seconds = 8.0

    def validate_input(self, query_type: str, value: str) -> str:
        domain = value.strip().lower().rstrip(".")
        if not domain or "." not in domain or " " in domain:
            raise ValidationError(f"Invalid domain for DNS lookup: {value!r}")
        return domain

    async def execute(self, query_type: str, normalized_value: str) -> ProviderExecutionResult:
        try:
            data = await asyncio.to_thread(_resolve_all_dns, normalized_value, self.timeout_seconds)
            finding = IntelligenceFinding(
                finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
                source_name=self.provider_name,
                source_reference=f"dns:{normalized_value}",
                verification_status=VerificationStatus.VERIFIED,
                confidence_level=ConfidenceLevel.HIGH,
                data=data,
                limitations=["DNS records reflect current resolver view and may vary by TTL/region."],
            )
            return ProviderExecutionResult(
                provider_name=self.provider_name,
                version=self.version,
                success=True,
                findings=[finding],
            )
        except Exception as exc:
            return ProviderExecutionResult(
                provider_name=self.provider_name,
                version=self.version,
                success=False,
                error=f"DNS provider error: {type(exc).__name__}: {exc}",
            )
