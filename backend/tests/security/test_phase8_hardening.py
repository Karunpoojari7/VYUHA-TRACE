"""Phase 8 security hardening tests: headers, rate limiting, SQLi, RBAC, consent bypass."""

from datetime import datetime, timezone

import pytest
from fastapi import Depends
from httpx import AsyncClient

from app.core.dependencies import require_roles
from app.core.permissions import RoleName
from app.main import app


@pytest.mark.asyncio
async def test_security_headers_present(client: AsyncClient) -> None:
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert resp.headers["referrer-policy"] == "no-referrer"
    assert resp.headers["cache-control"] == "no-store"
    assert "default-src 'none'" in resp.headers["content-security-policy"]


@pytest.mark.asyncio
async def test_rate_limiting_enforced_on_auth(client: AsyncClient) -> None:
    # Default RATE_LIMIT_AUTH is 10/minute; 11th request should return 429
    statuses: list[int] = []
    for i in range(12):
        r = await client.post(
            "/api/v1/auth/login",
            json={"email": f"nobody{i}@example.com", "password": "wrong"},
        )
        statuses.append(r.status_code)
    assert 429 in statuses


@pytest.mark.asyncio
async def test_sql_injection_payloads_safely_handled(client: AsyncClient) -> None:
    # Register a valid user
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "sqli@example.com",
            "username": "sqli_user",
            "password": "VeryStrongPassword!2026",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "sqli@example.com", "password": "VeryStrongPassword!2026"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # SQLi attempt in login email
    sqli_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com' OR '1'='1", "password": "x"},
    )
    assert sqli_login.status_code == 422

    # SQLi attempt in OSINT / identity lookup
    sqli_osint = await client.post(
        "/api/v1/osint/jobs",
        json={"query_type": "ip", "value": "8.8.8.8'; DROP TABLE users; --"},
        headers=headers,
    )
    assert sqli_osint.status_code == 422


@pytest.mark.asyncio
async def test_rbac_blocks_public_user_from_admin_route(client: AsyncClient) -> None:
    # Register temporary admin-protected test route on app
    @app.get("/api/v1/_test_admin_only")
    async def _admin_only(_user=Depends(require_roles(RoleName.ADMIN))) -> dict:
        return {"ok": True}

    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "pub_rbac@example.com",
            "username": "pub_rbac",
            "password": "VeryStrongPassword!2026",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "pub_rbac@example.com", "password": "VeryStrongPassword!2026"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    resp = await client.get("/api/v1/_test_admin_only", headers=headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_gps_consent_bypass_blocked(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "bypass@example.com",
            "username": "bypass_user",
            "password": "VeryStrongPassword!2026",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "bypass@example.com", "password": "VeryStrongPassword!2026"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Attempt GPS ingestion with fabricated session & device IDs
    resp = await client.post(
        "/api/v1/location/gps",
        json={
            "session_id": "00000000-0000-0000-0000-000000000000",
            "device_id": "00000000-0000-0000-0000-000000000000",
            "latitude": 12.97,
            "longitude": 77.59,
            "accuracy_meters": 5.0,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        },
        headers=headers,
    )
    assert resp.status_code == 403
