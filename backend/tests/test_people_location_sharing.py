"""Tests for consent-based people location sharing, invitations, isolation, and freshness."""

from datetime import datetime, timezone
import pytest
from httpx import AsyncClient


async def _login(client: AsyncClient, email: str, username: str) -> dict:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "VyuhaStrongPass123!"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "VyuhaStrongPass123!"},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.mark.asyncio
async def test_people_location_sharing_e2e_and_isolation(client: AsyncClient):
    h_a = await _login(client, "people_a@example.com", "people_a")
    h_b = await _login(client, "people_b@example.com", "people_b")
    h_c = await _login(client, "people_c@example.com", "people_c")

    # 1. User A invites User B with relationship label
    inv = await client.post(
        "/api/v1/location/invitations",
        headers=h_a,
        json={"relationship_label": "Friend", "expires_in_hours": 24},
    )
    assert inv.status_code == 201
    token = inv.json()["invitation_token"]

    # 2. User B previews and accepts invitation
    prev = await client.post(
        "/api/v1/location/invitations/preview",
        headers=h_b,
        json={"token": token},
    )
    assert prev.status_code == 200
    assert prev.json()["inviter_username"] == "people_a"

    acc = await client.post(
        "/api/v1/location/invitations/accept",
        headers=h_b,
        json={"token": token},
    )
    assert acc.status_code == 200
    conn_id = acc.json()["id"]
    # Accepting connection does NOT auto-enable sharing
    assert acc.json()["i_share_with_them"] is False
    assert acc.json()["sharing_to_me"] is False

    # 3. Single-use token: second accept fails
    dup = await client.post(
        "/api/v1/location/invitations/accept",
        headers=h_c,
        json={"token": token},
    )
    assert dup.status_code == 409

    # 4. User B enables sharing for User A + starts sharing + uploads GPS
    perm = await client.patch(
        f"/api/v1/location/connections/{conn_id}/permissions",
        headers=h_b,
        json={"share_my_location": True, "share_my_history": False},
    )
    assert perm.status_code == 200

    ctrl = await client.post(
        "/api/v1/location/sharing/control",
        headers=h_b,
        json={"action": "start", "duration_minutes": 60, "precision_mode": "precise"},
    )
    assert ctrl.status_code == 200
    assert ctrl.json()["sharing_status"] == "active"

    dev = await client.post(
        "/api/v1/location/devices",
        headers=h_b,
        json={"device_name": "PhoneB", "device_type": "android", "device_identifier": "b-01"},
    )
    cons = await client.post(
        "/api/v1/location/consent",
        headers=h_b,
        json={"purpose": "People sharing test", "device_id": dev.json()["id"], "expires_in_hours": 2},
    )
    sess = await client.post(
        "/api/v1/location/sessions",
        headers=h_b,
        json={"device_id": dev.json()["id"], "consent_id": cons.json()["id"], "duration_hours": 1},
    )
    gps = await client.post(
        "/api/v1/location/gps",
        headers=h_b,
        json={
            "session_id": sess.json()["id"],
            "device_id": dev.json()["id"],
            "latitude": 12.9716,
            "longitude": 77.5946,
            "accuracy_meters": 8.5,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert gps.status_code == 201

    # 5. User A retrieves User B's live location; User C sees nothing
    shared_a = await client.get("/api/v1/location/people/shared", headers=h_a)
    assert shared_a.status_code == 200
    assert len(shared_a.json()) == 1
    assert shared_a.json()[0]["contact_username"] == "people_b"
    assert shared_a.json()[0]["freshness"] == "live"
    assert shared_a.json()[0]["latitude"] == pytest.approx(12.9716)

    shared_c = await client.get("/api/v1/location/people/shared", headers=h_c)
    assert shared_c.status_code == 200
    assert len(shared_c.json()) == 0

    # 6. History denied until User B enables both allow_history_sharing & connection history
    hist_denied = await client.get(f"/api/v1/location/people/{conn_id}/history", headers=h_a)
    assert hist_denied.status_code == 403

    await client.post(
        "/api/v1/location/sharing/control",
        headers=h_b,
        json={"action": "configure", "allow_history_sharing": True},
    )
    await client.patch(
        f"/api/v1/location/connections/{conn_id}/permissions",
        headers=h_b,
        json={"share_my_history": True},
    )
    hist_ok = await client.get(f"/api/v1/location/people/{conn_id}/history", headers=h_a)
    assert hist_ok.status_code == 200
    assert len(hist_ok.json()) == 1

    # 7. User B stops sharing -> User A no longer receives coordinates
    await client.post(
        "/api/v1/location/sharing/control",
        headers=h_b,
        json={"action": "stop"},
    )
    shared_stopped = await client.get("/api/v1/location/people/shared", headers=h_a)
    assert shared_stopped.status_code == 200
    assert shared_stopped.json()[0]["freshness"] == "stopped"
    assert shared_stopped.json()[0]["latitude"] is None

    # 8. Non-member User C receives 404 (never 403) when probing connection history
    hist_non_member = await client.get(
        f"/api/v1/location/people/{conn_id}/history", headers=h_c
    )
    assert hist_non_member.status_code == 404

    # 9. User B deletes their own location history
    del_hist = await client.delete("/api/v1/location/me/history", headers=h_b)
    assert del_hist.status_code == 200
    assert del_hist.json()["success"] is True
    assert del_hist.json()["deleted_count"] >= 1

    my_hist_after = await client.get("/api/v1/location/me/history", headers=h_b)
    assert my_hist_after.status_code == 200
    assert my_hist_after.json() == []


@pytest.mark.asyncio
async def test_invitation_single_use_hashed_no_auto_share_and_freshness_ages(
    client: AsyncClient, db_session
):
    from datetime import timedelta
    from sqlalchemy import select
    from app.services.location.models import LocationEvent, LocationInvitation

    h_a = await _login(client, "ws_a@example.com", "ws_a")
    h_b = await _login(client, "ws_b@example.com", "ws_b")
    h_c = await _login(client, "ws_c@example.com", "ws_c")

    # Create invitation and verify token is stored hashed (never plaintext)
    inv_resp = await client.post(
        "/api/v1/location/invitations",
        headers=h_a,
        json={"relationship_label": "Friend", "expires_in_hours": 1},
    )
    assert inv_resp.status_code == 201
    token = inv_resp.json()["invitation_token"]
    inv_id = inv_resp.json()["id"]

    inv_row = (
        await db_session.execute(
            select(LocationInvitation).where(LocationInvitation.id == inv_id)
        )
    ).scalar_one()
    assert inv_row.token_hash != token
    assert len(inv_row.token_hash) == 64

    # Accepting does NOT start location sharing
    acc = await client.post(
        "/api/v1/location/invitations/accept",
        headers=h_b,
        json={"token": token, "relationship_label": "Friend"},
    )
    assert acc.status_code == 200
    assert acc.json()["sharing_to_me"] is False
    assert acc.json()["i_share_with_them"] is False
    conn_id = acc.json()["id"]

    # Single-use: reusing the same invitation token fails
    reuse = await client.post(
        "/api/v1/location/invitations/accept",
        headers=h_c,
        json={"token": token, "relationship_label": "Intruder"},
    )
    assert reuse.status_code in (400, 404, 409, 422)

    # Expired invitation is rejected
    inv_exp = await client.post(
        "/api/v1/location/invitations",
        headers=h_a,
        json={"relationship_label": "Expired", "expires_in_hours": 1},
    )
    exp_id = inv_exp.json()["id"]
    exp_tok = inv_exp.json()["invitation_token"]
    exp_row = (
        await db_session.execute(
            select(LocationInvitation).where(LocationInvitation.id == exp_id)
        )
    ).scalar_one()
    exp_row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    await db_session.flush()

    exp_acc = await client.post(
        "/api/v1/location/invitations/accept",
        headers=h_c,
        json={"token": exp_tok},
    )
    assert exp_acc.status_code in (400, 404, 410, 422)

    # User B grants consent and posts an OLD fix (15 minutes ago -> stale, never 'live')
    await client.post(
        "/api/v1/location/sharing/control",
        headers=h_b,
        json={"action": "start", "duration_minutes": 60, "precision_mode": "precise"},
    )
    await client.patch(
        f"/api/v1/location/connections/{conn_id}/permissions",
        headers=h_b,
        json={"share_my_location": True},
    )
    dev = await client.post(
        "/api/v1/location/devices",
        headers=h_b,
        json={
            "device_name": "PhoneB",
            "device_type": "android",
            "device_identifier": "dev-b-old-fix",
        },
    )
    consent = await client.post(
        "/api/v1/location/consent",
        headers=h_b,
        json={"purpose": "share", "consent_version": "1.0", "device_id": dev.json()["id"]},
    )
    sess = await client.post(
        "/api/v1/location/sessions",
        headers=h_b,
        json={"device_id": dev.json()["id"], "consent_id": consent.json()["id"], "duration_hours": 4},
    )
    # 5 minutes ago -> last_known, never 'live'
    old_ts = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    gps = await client.post(
        "/api/v1/location/gps",
        headers=h_b,
        json={
            "device_id": dev.json()["id"],
            "session_id": sess.json()["id"],
            "latitude": 12.9716,
            "longitude": 77.5946,
            "accuracy_meters": 10.0,
            "captured_at": old_ts,
        },
    )
    assert gps.status_code == 201
    shared_last_known = await client.get("/api/v1/location/people/shared", headers=h_a)
    assert shared_last_known.status_code == 200
    assert shared_last_known.json()[0]["freshness"] == "last_known"

    # Update captured_at to 2 hours ago -> stale, never 'live'
    ev_row = (
        await db_session.execute(
            select(LocationEvent).where(LocationEvent.id == gps.json()["id"])
        )
    ).scalar_one()
    ev_row.captured_at = datetime.now(timezone.utc) - timedelta(hours=2)
    await db_session.flush()
    shared_stale = await client.get("/api/v1/location/people/shared", headers=h_a)
    assert shared_stale.json()[0]["freshness"] == "stale"


def test_websocket_stream_auth_expiry_non_member_and_sharing_ended(tmp_path):
    import asyncio
    from datetime import timedelta
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
    from sqlalchemy.pool import StaticPool
    from starlette.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect
    from app.core.async_database import get_async_db
    from app.models import Base
    from app.core.security import create_access_token
    from app.main import app

    db_file = tmp_path / "ws_test.db"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def _init_schema():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_init_schema())

    async def _override_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_async_db] = _override_db
    try:
        with TestClient(app) as tc:
            for em, un in [
                ("wsa@example.com", "wsa"),
                ("wsb@example.com", "wsb"),
                ("wsc@example.com", "wsc"),
            ]:
                tc.post("/api/v1/auth/register", json={"email": em, "username": un, "password": "VyuhaStrongPass123!"})

            tok_a = tc.post("/api/v1/auth/login", json={"email": "wsa@example.com", "password": "VyuhaStrongPass123!"}).json()["access_token"]
            tok_b = tc.post("/api/v1/auth/login", json={"email": "wsb@example.com", "password": "VyuhaStrongPass123!"}).json()["access_token"]
            tok_c = tc.post("/api/v1/auth/login", json={"email": "wsc@example.com", "password": "VyuhaStrongPass123!"}).json()["access_token"]
            ha = {"Authorization": f"Bearer {tok_a}"}
            hb = {"Authorization": f"Bearer {tok_b}"}

            # 1. Expired JWT closes WebSocket with 4401
            expired_tok = create_access_token(
                subject="nonexistent-or-expired",
                role="USER",
                session_id="sid",
                expires_delta=timedelta(seconds=-10),
            )
            with tc.websocket_connect("/api/v1/location/stream") as ws:
                ws.send_json({"token": expired_tok})
                with pytest.raises(WebSocketDisconnect) as exc_info:
                    ws.receive_json()
                assert exc_info.value.code == 4401

            # 2. Establish sharing from B -> A
            inv = tc.post("/api/v1/location/invitations", headers=ha, json={"relationship_label": "Friend"}).json()
            conn_id = tc.post("/api/v1/location/invitations/accept", headers=hb, json={"token": inv["invitation_token"]}).json()["id"]
            tc.post("/api/v1/location/sharing/control", headers=hb, json={"action": "start", "duration_minutes": 60, "precision_mode": "precise"})
            tc.patch(f"/api/v1/location/connections/{conn_id}/permissions", headers=hb, json={"share_my_location": True})
            dev = tc.post("/api/v1/location/devices", headers=hb, json={"device_name": "PhoneWS", "device_type": "android", "device_identifier": "ws-dev-1"}).json()
            con = tc.post("/api/v1/location/consent", headers=hb, json={"purpose": "People sharing WS test", "device_id": dev["id"], "expires_in_hours": 2}).json()
            sess = tc.post("/api/v1/location/sessions", headers=hb, json={"device_id": dev["id"], "consent_id": con["id"], "duration_hours": 4}).json()
            gps_r = tc.post("/api/v1/location/gps", headers=hb, json={"device_id": dev["id"], "session_id": sess["id"], "latitude": 12.97, "longitude": 77.59, "accuracy_meters": 5.0, "captured_at": datetime.now(timezone.utc).isoformat()})
            assert gps_r.status_code == 201

            # 3. Non-authorized third user C receives empty contacts
            with tc.websocket_connect("/api/v1/location/stream", headers={"Authorization": f"Bearer {tok_c}"}) as ws_c:
                msg_c = ws_c.receive_json()
                assert msg_c["type"] == "shared_locations"
                assert msg_c["contacts"] == []

            # 4. User A connects via first-message handshake, receives live, then B stops -> sharing_ended emitted within ~2s
            with tc.websocket_connect("/api/v1/location/stream") as ws_a:
                ws_a.send_json({"token": tok_a})
                first = ws_a.receive_json()
                assert first["type"] == "shared_locations"
                assert first["contacts"][0]["freshness"] == "live"

                # B stops sharing mid-stream
                tc.post("/api/v1/location/sharing/control", headers=hb, json={"action": "stop"})

                ended_msg = ws_a.receive_json()
                assert ended_msg["type"] == "sharing_ended"
                assert conn_id in ended_msg["connection_ids"]
                next_msg = ws_a.receive_json()
                assert next_msg["type"] == "shared_locations"
                assert next_msg["contacts"][0]["freshness"] == "stopped"
                assert next_msg["contacts"][0]["latitude"] is None
    finally:
        app.dependency_overrides.pop(get_async_db, None)
        asyncio.run(engine.dispose())
