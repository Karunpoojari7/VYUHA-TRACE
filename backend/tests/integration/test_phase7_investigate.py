"""Phase 7 integration tests for the Unified Intelligence Pipeline (/api/v1/investigate)."""

import pytest
from httpx import AsyncClient


async def _register_login(client: AsyncClient, email: str, username: str) -> dict[str, str]:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "VeryStrongPassword!2026"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "VeryStrongPassword!2026"},
    )
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.mark.asyncio
async def test_investigate_phone_never_triggers_gps_or_osint(client: AsyncClient) -> None:
    headers = await _register_login(client, "inv_phone@example.com", "inv_phone_user")

    resp = await client.post(
        "/api/v1/investigate",
        json={
            "input_type": "phone",
            "value": "+919876543210",
            "services": ["identity", "osint", "location", "ai"],
            "options": {
                "include_public_sources": True,
                "include_authorized_location": True,
                "generate_ai_report": True,
            },
        },
        headers=headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["status"] == "completed"
    assert body["identity"]["is_valid"] is True
    assert body["osint"]["findings"] == []
    assert body["location"]["available"] is False
    assert body["location"]["precision"] == "none"
    assert "cannot independently reveal GPS" in body["location"]["reason"]
    assert body["ai_analysis"]["summary"] != ""


@pytest.mark.asyncio
async def test_investigate_ip_idempotency_retrieval_and_cross_user_isolation(
    client: AsyncClient,
) -> None:
    headers_a = await _register_login(client, "inv_a@example.com", "inv_a")
    headers_b = await _register_login(client, "inv_b@example.com", "inv_b")

    req_body = {
        "input_type": "ip",
        "value": "192.168.1.50",
        "services": ["identity", "osint", "location", "ai"],
        "idempotency_key": "inv-ip-001",
    }
    r1 = await client.post("/api/v1/investigate", json=req_body, headers=headers_a)
    assert r1.status_code == 200
    inv_id = r1.json()["investigation_id"]

    # Idempotency returns same investigation_id
    r2 = await client.post("/api/v1/investigate", json=req_body, headers=headers_a)
    assert r2.status_code == 200
    assert r2.json()["investigation_id"] == inv_id

    # Owner can retrieve
    get_a = await client.get(f"/api/v1/investigate/{inv_id}", headers=headers_a)
    assert get_a.status_code == 200

    # Different user cannot retrieve
    get_b = await client.get(f"/api/v1/investigate/{inv_id}", headers=headers_b)
    assert get_b.status_code == 404

    # Cancel endpoint
    cancel_a = await client.post(f"/api/v1/investigate/{inv_id}/cancel", headers=headers_a)
    assert cancel_a.status_code == 200
    assert cancel_a.json()["cancelled"] is True
