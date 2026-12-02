"""Phase 4 tests for Location Service: consent, devices, sessions, GPS, IP, retention."""

from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.location.geospatial import haversine_distance_meters
from app.services.location.models import LocationEvent
from app.services.location.repository import LocationRepository


async def _register_and_login(client: AsyncClient, email: str, username: str) -> dict[str, str]:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "VeryStrongPassword!2026"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "VeryStrongPassword!2026"},
    )
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_haversine_distance() -> None:
    # Bengaluru to Mysuru ~128-140 km straight line
    dist = haversine_distance_meters(12.9716, 77.5946, 12.2958, 76.6394)
    assert 120_000 < dist < 140_000


@pytest.mark.asyncio
async def test_location_full_consent_session_gps_and_revocation_flow(client: AsyncClient) -> None:
    headers_a = await _register_and_login(client, "loc_a@example.com", "loc_user_a")
    headers_b = await _register_and_login(client, "loc_b@example.com", "loc_user_b")

    # 1. Register device for User A
    dev_resp = await client.post(
        "/api/v1/location/devices",
        json={"device_name": "Pixel 9", "device_type": "mobile", "device_identifier": "dev-a-001"},
        headers=headers_a,
    )
    assert dev_resp.status_code == 201
    device_id = dev_resp.json()["id"]

    # 2. Grant consent for User A
    cons_resp = await client.post(
        "/api/v1/location/consent",
        json={
            "purpose": "Authorized field safety check-in",
            "consent_version": "1.0",
            "device_id": device_id,
            "expires_in_hours": 12,
        },
        headers=headers_a,
    )
    assert cons_resp.status_code == 201
    consent_id = cons_resp.json()["id"]

    # 3. User B cannot create session using User A's device/consent
    bad_sess = await client.post(
        "/api/v1/location/sessions",
        json={"device_id": device_id, "consent_id": consent_id, "duration_hours": 2},
        headers=headers_b,
    )
    assert bad_sess.status_code == 403

    # 4. User A creates sharing session
    sess_resp = await client.post(
        "/api/v1/location/sessions",
        json={"device_id": device_id, "consent_id": consent_id, "duration_hours": 2},
        headers=headers_a,
    )
    assert sess_resp.status_code == 201
    session_id = sess_resp.json()["id"]

    # 5. Invalid GPS coordinates rejected
    bad_gps = await client.post(
        "/api/v1/location/gps",
        json={
            "session_id": session_id,
            "device_id": device_id,
            "latitude": 95.0,
            "longitude": 77.5946,
            "accuracy_meters": 10.0,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        },
        headers=headers_a,
    )
    assert bad_gps.status_code == 422

    # 6. Valid GPS event ingested
    gps_resp = await client.post(
        "/api/v1/location/gps",
        json={
            "session_id": session_id,
            "device_id": device_id,
            "latitude": 12.9716,
            "longitude": 77.5946,
            "accuracy_meters": 8.5,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        },
        headers=headers_a,
    )
    assert gps_resp.status_code == 201
    assert gps_resp.json()["precision_level"] == "precise"

    # 7. User A can view latest & history; User B has no access to User A's records
    latest_a = await client.get("/api/v1/location/me/latest", headers=headers_a)
    assert latest_a.status_code == 200
    assert latest_a.json()["latitude"] == 12.9716

    latest_b = await client.get("/api/v1/location/me/latest", headers=headers_b)
    assert latest_b.status_code == 404

    hist_a = await client.get("/api/v1/location/me/history", headers=headers_a)
    assert hist_a.status_code == 200
    assert len(hist_a.json()) == 1

    # 8. Revoke consent -> GPS ingestion MUST immediately fail
    rev_resp = await client.delete(f"/api/v1/location/consent/{consent_id}", headers=headers_a)
    assert rev_resp.status_code == 200
    assert rev_resp.json()["revoked_at"] is not None

    gps_after_revoke = await client.post(
        "/api/v1/location/gps",
        json={
            "session_id": session_id,
            "device_id": device_id,
            "latitude": 12.9720,
            "longitude": 77.5950,
            "accuracy_meters": 10.0,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        },
        headers=headers_a,
    )
    assert gps_after_revoke.status_code == 403

    # 9. Stop session
    stop_resp = await client.post(f"/api/v1/location/sessions/{session_id}/stop", headers=headers_a)
    assert stop_resp.status_code == 200
    assert stop_resp.json()["status"] == "stopped"


@pytest.mark.asyncio
async def test_location_ip_rejects_private_and_accepts_public(client: AsyncClient) -> None:
    headers = await _register_and_login(client, "loc_ip@example.com", "loc_ip_user")

    priv = await client.post(
        "/api/v1/location/ip",
        json={"ip_address": "192.168.1.10"},
        headers=headers,
    )
    assert priv.status_code == 422

    pub = await client.post(
        "/api/v1/location/ip",
        json={"ip_address": "8.8.8.8"},
        headers=headers,
    )
    assert pub.status_code == 200
    assert pub.json()["precision"] in ("approximate", "none")


@pytest.mark.asyncio
async def test_location_retention_purge(db_session: AsyncSession) -> None:
    repo = LocationRepository(db_session)
    now = datetime.now(timezone.utc)
    expired_event = LocationEvent(
        user_id="user-ret-1",
        source_type="authorized_gps",
        precision_level="precise",
        coordinates="SRID=4326;POINT(77.5946 12.9716)",
        latitude=12.9716,
        longitude=77.5946,
        captured_at=now - timedelta(days=40),
        received_at=now - timedelta(days=40),
        retention_days=30,
        retention_expires_at=now - timedelta(days=10),
    )
    await repo.create_location_event(expired_event)
    await db_session.commit()

    purged = await repo.purge_expired_events(now=now)
    assert purged == 1
