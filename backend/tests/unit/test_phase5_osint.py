"""Phase 5 tests for OSINT Service: DNS, Domain RDAP/CT, Username, Email, IP, isolation."""

import json
import socket
from unittest.mock import patch

import httpx
import pytest
import respx
from httpx import AsyncClient

from app.services.osint.dns.provider import DNSProvider
from app.services.osint.domain.provider import DomainProvider
from app.services.osint.job_manager import execute_providers_isolated
from app.services.osint.providers.base import BaseOSINTProvider, ProviderExecutionResult


async def _auth_headers(client: AsyncClient) -> dict[str, str]:
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "osint@example.com",
            "username": "osint_user",
            "password": "VeryStrongPassword!2026",
        },
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "osint@example.com", "password": "VeryStrongPassword!2026"},
    )
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.mark.asyncio
async def test_dns_provider_with_mocked_resolver() -> None:
    fake_dns = {
        "domain": "example.com",
        "records": {
            "A": ["93.184.216.34"],
            "AAAA": [],
            "MX": [{"preference": 10, "exchange": "mail.example.com"}],
            "NS": ["a.iana-servers.net"],
            "TXT": ["v=spf1 -all"],
            "CNAME": [],
            "SOA": [],
        },
        "spf": ["v=spf1 -all"],
        "dmarc": ["v=DMARC1; p=reject;"],
        "errors": {},
        "queried_at": "2026-12-02T00:00:00+00:00",
    }
    provider = DNSProvider()
    with patch("app.services.osint.dns.provider._resolve_all_dns", return_value=fake_dns):
        res = await provider.execute("domain", "example.com")
    assert res.success is True
    assert len(res.findings) == 1
    assert res.findings[0].data["records"]["MX"][0]["exchange"] == "mail.example.com"


@pytest.mark.asyncio
async def test_domain_rdap_and_ct_provider() -> None:
    fake_public = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
    rdap_payload = {
        "ldhName": "EXAMPLE.COM",
        "status": ["client delete prohibited"],
        "nameservers": [{"ldhName": "A.IANA-SERVERS.NET"}],
        "events": [{"eventAction": "registration", "eventDate": "1995-08-14T04:00:00Z"}],
    }
    ct_payload = [
        {"name_value": "example.com\nwww.example.com"},
    ]

    with patch("app.utils.ssrf_client.socket.getaddrinfo", return_value=fake_public):
        with respx.mock(assert_all_mocked=False) as router:
            router.get("https://93.184.216.34:443/domain/example.com").mock(
                return_value=httpx.Response(200, text=json.dumps(rdap_payload))
            )
            router.get("https://93.184.216.34:443/?q=example.com&output=json").mock(
                return_value=httpx.Response(200, text=json.dumps(ct_payload))
            )
            provider = DomainProvider()
            res = await provider.execute("domain", "example.com")

    assert res.success is True
    assert len(res.findings) == 2
    assert res.findings[0].source_name == "rdap_org"
    assert res.findings[1].source_name == "crt_sh_ct_logs"


@pytest.mark.asyncio
async def test_provider_failure_isolation() -> None:
    class FailingProvider(BaseOSINTProvider):
        provider_name = "failing_provider"
        supported_query_types = frozenset({"domain"})

        def validate_input(self, query_type: str, value: str) -> str:
            return value

        async def execute(self, query_type: str, normalized_value: str) -> ProviderExecutionResult:
            raise RuntimeError("Upstream crashed")

    class HealthyProvider(BaseOSINTProvider):
        provider_name = "healthy_provider"
        supported_query_types = frozenset({"domain"})

        def validate_input(self, query_type: str, value: str) -> str:
            return value

        async def execute(self, query_type: str, normalized_value: str) -> ProviderExecutionResult:
            from app.core.findings import ConfidenceLevel, FindingType, IntelligenceFinding, VerificationStatus

            return ProviderExecutionResult(
                provider_name=self.provider_name,
                version="1.0",
                success=True,
                findings=[
                    IntelligenceFinding(
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name=self.provider_name,
                        source_reference="ok",
                        verification_status=VerificationStatus.VERIFIED,
                        confidence_level=ConfidenceLevel.HIGH,
                        data={"ok": True},
                    )
                ],
            )

    findings, errors = await execute_providers_isolated(
        "domain", "example.com", [FailingProvider(), HealthyProvider()]
    )
    assert len(findings) == 1
    assert "failing_provider" in errors
    assert "healthy_provider" not in errors


@pytest.mark.asyncio
async def test_osint_jobs_api_idempotency_and_cancellation(client: AsyncClient) -> None:
    headers = await _auth_headers(client)

    # Create IP OSINT job for private IP (does not require external network)
    resp1 = await client.post(
        "/api/v1/osint/jobs",
        json={
            "query_type": "ip",
            "value": "192.168.10.5",
            "idempotency_key": "idem-ip-001",
            "execute_sync": True,
        },
        headers=headers,
    )
    assert resp1.status_code == 201
    job1 = resp1.json()
    assert job1["status"] == "completed"
    assert len(job1["findings"]) == 1

    # Idempotency returns the exact same job
    resp2 = await client.post(
        "/api/v1/osint/jobs",
        json={
            "query_type": "ip",
            "value": "192.168.10.5",
            "idempotency_key": "idem-ip-001",
            "execute_sync": True,
        },
        headers=headers,
    )
    assert resp2.status_code == 201
    assert resp2.json()["job_id"] == job1["job_id"]

    # Retrieve job status
    get_resp = await client.get(f"/api/v1/osint/jobs/{job1['job_id']}", headers=headers)
    assert get_resp.status_code == 200

    # Cancel job
    cancel_resp = await client.post(
        f"/api/v1/osint/jobs/{job1['job_id']}/cancel", headers=headers
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["cancelled"] is True
