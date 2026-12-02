"""Phase 2 tests: Argon2id, JWT, refresh rotation/reuse, RBAC, audit logging, DB isolation."""

from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import RoleName
from app.core.security import (
    compute_hmac_fingerprint,
    create_access_token,
    decode_access_token,
    decrypt_sensitive,
    encrypt_sensitive,
    hash_password,
    verify_password,
)
from app.core.sync_database import dispose_sync_engine, get_sync_db, get_sync_engine
from app.models import AuditLog, Base, Role, User


def test_argon2id_hashing() -> None:
    pw = "SuperStrongPassphrase!2026"
    hashed = hash_password(pw)
    assert hashed.startswith("$argon2id$")
    assert verify_password(pw, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_encryption_and_hmac_separation() -> None:
    identifier = "+919876543210"
    enc1 = encrypt_sensitive(identifier)
    enc2 = encrypt_sensitive(identifier)
    assert enc1 != identifier
    assert enc1 != enc2  # Fernet uses random IV
    assert decrypt_sensitive(enc1) == identifier

    fp1 = compute_hmac_fingerprint(identifier)
    fp2 = compute_hmac_fingerprint(identifier)
    assert fp1 == fp2
    assert len(fp1) == 64
    assert fp1 != enc1


def test_expired_and_invalid_jwt() -> None:
    expired = create_access_token(
        subject="user-1",
        role=RoleName.PUBLIC_USER.value,
        session_id="sess-1",
        expires_delta=timedelta(seconds=-10),
    )
    with pytest.raises(Exception):
        decode_access_token(expired)

    with pytest.raises(Exception):
        decode_access_token("not.a.valid.jwt")


@pytest.mark.asyncio
async def test_register_login_refresh_rotation_and_reuse_detection(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    # Register
    reg_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "analyst@example.com",
            "username": "analyst_01",
            "password": "VeryStrongPassword!2026",
        },
    )
    assert reg_resp.status_code == 201
    user_data = reg_resp.json()
    assert user_data["role"] == "PUBLIC_USER"

    # Login
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@example.com", "password": "VeryStrongPassword!2026"},
    )
    assert login_resp.status_code == 200
    tokens = login_resp.json()
    access_1 = tokens["access_token"]
    refresh_1 = tokens["refresh_token"]

    # Access /me
    me_resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_1}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "analyst@example.com"

    # Rotate refresh token
    ref_resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert ref_resp.status_code == 200
    tokens_2 = ref_resp.json()
    refresh_2 = tokens_2["refresh_token"]
    access_2 = tokens_2["access_token"]
    assert refresh_2 != refresh_1

    # Reuse old refresh_1 -> MUST detect reuse and revoke entire token family (including refresh_2!)
    reuse_resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert reuse_resp.status_code == 401

    # Now refresh_2 must ALSO be revoked
    ref2_resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_2})
    assert ref2_resp.status_code == 401

    # And access_2 whose session was revoked must be rejected
    me2_resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_2}"})
    assert me2_resp.status_code == 401

    # Verify audit logs recorded registration, login, refresh, and reuse detection
    audit_rows = (await db_session.execute(select(AuditLog))).scalars().all()
    event_types = {row.event_type for row in audit_rows}
    assert "user_registered" in event_types
    assert "auth_login" in event_types
    assert "auth_refresh" in event_types
    assert "refresh_token_reuse_detected" in event_types


@pytest.mark.asyncio
async def test_logout_revokes_session(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "logoutuser@example.com",
            "username": "logoutuser",
            "password": "VeryStrongPassword!2026",
        },
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "logoutuser@example.com", "password": "VeryStrongPassword!2026"},
    )
    tokens = login_resp.json()

    logout_resp = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": tokens["refresh_token"]},
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert logout_resp.status_code == 200

    # Access token tied to logged-out session must now fail
    me_resp = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me_resp.status_code == 401


@pytest.mark.asyncio
async def test_database_transaction_rollback(db_session: AsyncSession) -> None:
    role = Role(name="TEMP_ROLE", description="rollback test")
    db_session.add(role)
    await db_session.flush()
    await db_session.rollback()

    found = (await db_session.execute(select(Role).where(Role.name == "TEMP_ROLE"))).scalar_one_or_none()
    assert found is None


def test_sync_worker_session_isolation() -> None:
    engine = get_sync_engine()
    Base.metadata.create_all(bind=engine)
    try:
        with get_sync_db() as session:
            role = Role(name="WORKER_ROLE", description="sync worker test")
            session.add(role)
        with get_sync_db() as session:
            found = session.execute(select(Role).where(Role.name == "WORKER_ROLE")).scalar_one()
            assert found.name == "WORKER_ROLE"
    finally:
        Base.metadata.drop_all(bind=engine)
        dispose_sync_engine()
