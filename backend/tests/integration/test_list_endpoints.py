"""Tests for owner-scoped list endpoints added for Web App integration."""

import pytest
from httpx import AsyncClient


async def _login(client: AsyncClient, email: str, username: str) -> dict[str, str]:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "VeryStrongPassword!2026"},
    )
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "VeryStrongPassword!2026"},
    )
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.mark.asyncio
async def test_owner_scoped_list_endpoints(client: AsyncClient) -> None:
    headers_a = await _login(client, "list_a@example.com", "list_a")
    headers_b = await _login(client, "list_b@example.com", "list_b")

    # User A creates device, consent, session, osint job, investigation, ai report
    dev = await client.post(
        "/api/v1/location/devices",
        json={"device_name": "WebDev", "device_type": "web", "device_identifier": "web-01"},
        headers=headers_a,
    )
    dev_id = dev.json()["id"]
    cons = await client.post(
        "/api/v1/location/consent",
        json={"purpose": "List test", "device_id": dev_id, "expires_in_hours": 2},
        headers=headers_a,
    )
    await client.post(
        "/api/v1/location/sessions",
        json={"device_id": dev_id, "consent_id": cons.json()["id"], "duration_hours": 1},
        headers=headers_a,
    )
    await client.post(
        "/api/v1/osint/jobs",
        json={"query_type": "ip", "value": "192.168.0.1", "execute_sync": True},
        headers=headers_a,
    )
    await client.post(
        "/api/v1/investigate",
        json={"input_type": "imei", "value": "356938035643809"},
        headers=headers_a,
    )
    await client.post(
        "/api/v1/ai/report",
        json={"title": "List Report", "findings": []},
        headers=headers_a,
    )

    # User A sees 1 of each; User B sees 0 of each
    for path in (
        "/api/v1/location/devices",
        "/api/v1/location/consent",
        "/api/v1/location/sessions",
        "/api/v1/osint/jobs",
        "/api/v1/investigate",
        "/api/v1/ai/reports",
    ):
        ra = await client.get(path, headers=headers_a)
        rb = await client.get(path, headers=headers_b)
        assert ra.status_code == 200, path
        expected_a = 2 if path == "/api/v1/investigate" else 1
        assert len(ra.json()) == expected_a, path
        assert rb.status_code == 200, path
        assert len(rb.json()) == 0, path
