"""Tests for Universal Search validation, OSINT job history persistence, and isolation."""

from datetime import datetime, timezone
import pytest
from httpx import AsyncClient


async def _register_and_login(client: AsyncClient, email: str, username: str, password: str) -> dict:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": password},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_universal_search_phone_and_invalid_payload(client: AsyncClient):
    headers = await _register_and_login(
        client, "uni_phone@example.com", "uni_phone_user", "VyuhaStrongPass123!"
    )

    # Missing 'value' field returns 422
    bad_resp = await client.post(
        "/api/v1/investigate",
        headers=headers,
        json={"input_type": "phone", "input_value": "+919876543210"},
    )
    assert bad_resp.status_code == 422

    # Valid phone payload succeeds
    ok_resp = await client.post(
        "/api/v1/investigate",
        headers=headers,
        json={
            "input_type": "phone",
            "value": "+919876543210",
            "execute_sync": True,
            "options": {
                "include_public_sources": True,
                "include_authorized_location": False,
                "generate_ai_report": True,
            },
        },
    )
    assert ok_resp.status_code == 200
    assert ok_resp.json()["status"] == "completed"


@pytest.mark.asyncio
async def test_osint_job_appears_in_history_with_user_isolation(client: AsyncClient):
    headers_a = await _register_and_login(
        client, "osint_a@example.com", "osint_user_a", "VyuhaStrongPass123!"
    )
    headers_b = await _register_and_login(
        client, "osint_b@example.com", "osint_user_b", "VyuhaStrongPass123!"
    )

    job_resp = await client.post(
        "/api/v1/osint/jobs",
        headers=headers_a,
        json={"query_type": "domain", "value": "example.com", "execute_sync": True},
    )
    assert job_resp.status_code == 201
    job_id = job_resp.json()["job_id"]

    # User A sees the OSINT job in /api/v1/investigate history
    hist_a = await client.get("/api/v1/investigate", headers=headers_a)
    assert hist_a.status_code == 200
    ids_a = [item["investigation_id"] for item in hist_a.json()]
    assert job_id in ids_a

    # User A can open the saved OSINT job report via /api/v1/investigate/{job_id}
    detail_a = await client.get(f"/api/v1/investigate/{job_id}", headers=headers_a)
    assert detail_a.status_code == 200
    assert detail_a.json()["investigation_id"] == job_id

    # User B cannot see User A's OSINT job in history or detail
    hist_b = await client.get("/api/v1/investigate", headers=headers_b)
    assert hist_b.status_code == 200
    assert job_id not in [item["investigation_id"] for item in hist_b.json()]

    detail_b = await client.get(f"/api/v1/investigate/{job_id}", headers=headers_b)
    assert detail_b.status_code == 404

    # User B cannot delete User A's OSINT job
    del_b = await client.delete(f"/api/v1/investigate/{job_id}", headers=headers_b)
    assert del_b.status_code == 404

    # User A can delete their own OSINT job and it disappears from history
    del_a = await client.delete(f"/api/v1/investigate/{job_id}", headers=headers_a)
    assert del_a.status_code == 200
    assert del_a.json()["success"] is True

    detail_a_after = await client.get(f"/api/v1/investigate/{job_id}", headers=headers_a)
    assert detail_a_after.status_code == 404


@pytest.mark.asyncio
async def test_osint_sources_health_and_focused_endpoints(client: AsyncClient):
    headers = await _register_and_login(
        client, "osint_health@example.com", "osint_health_user", "VyuhaStrongPass123!"
    )

    health = await client.get("/api/v1/osint/sources/health", headers=headers)
    assert health.status_code == 200
    body = health.json()
    assert body["overall_status"] == "healthy" or body["overall_status"].startswith("degraded (")
    source_ids = {s["source_id"] for s in body["sources"]}
    assert {
        "phonenumbers",
        "imei_tac_luhn",
        "dns_resolver",
        "rdap_org",
        "crt_sh",
        "shodan_internetdb",
        "tor_exit_list",
        "maxmind_geolite2",
        "abuseipdb",
        "greynoise",
        "hibp_breach_check",
    } <= source_ids
    check_types = {s["source_id"]: s["check_type"] for s in body["sources"]}
    assert check_types["phonenumbers"] == "local"
    assert check_types["rdap_org"] == "network"
    assert check_types["maxmind_geolite2"] == "config"

    mobile = await client.post(
        "/api/v1/osint/mobile",
        headers=headers,
        json={"value": "+919876543210"},
    )
    assert mobile.status_code == 200
    assert mobile.json()["findings"][0]["verification_status"] == "verified"

    imei = await client.post(
        "/api/v1/osint/imei",
        headers=headers,
        json={"value": "863494076977819"},
    )
    assert imei.status_code == 200
    assert imei.json()["findings"][0]["verification"] == "verified"
    assert imei.json()["findings"][1]["verification"] == "unavailable"

    imeisv = await client.post(
        "/api/v1/osint/imei",
        headers=headers,
        json={"value": "8634940769778101"},
    )
    assert imeisv.status_code == 200
    assert imeisv.json()["metadata"]["format_type"] == "IMEISV_16"

    # Private IP must be rejected on focused /osint/ip endpoint
    priv_ip = await client.post(
        "/api/v1/osint/ip",
        headers=headers,
        json={"value": "192.168.1.1"},
    )
    assert priv_ip.status_code == 422

    # Health reports degraded with counts when optional keys are absent
    assert "degraded (" in body["overall_status"]
