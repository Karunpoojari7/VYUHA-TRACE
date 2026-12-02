"""Phase 9 end-to-end integration tests across all four core services and Celery worker."""

import json
import socket
from datetime import datetime, timezone
from unittest.mock import patch

import httpx
import pytest
import respx
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import encrypt_sensitive
from app.core.sync_database import dispose_sync_engine, get_sync_db, get_sync_engine
from app.models import AIReport, AuditLog, Base, IntelligenceResult, OsintJob, Role, User
from app.services.osint.job_manager import run_osint_job_task


@pytest.mark.asyncio
async def test_full_four_service_investigation_and_audit_trail(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    # 1. Register & Login
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "e2e@example.com",
            "username": "e2e_analyst",
            "password": "VeryStrongPassword!2026",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "e2e@example.com", "password": "VeryStrongPassword!2026"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # 2. Setup authorized GPS location
    dev = await client.post(
        "/api/v1/location/devices",
        json={"device_name": "FieldUnit", "device_type": "mobile", "device_identifier": "e2e-dev-1"},
        headers=headers,
    )
    device_id = dev.json()["id"]
    cons = await client.post(
        "/api/v1/location/consent",
        json={"purpose": "E2E authorized check", "device_id": device_id, "expires_in_hours": 4},
        headers=headers,
    )
    consent_id = cons.json()["id"]
    sess = await client.post(
        "/api/v1/location/sessions",
        json={"device_id": device_id, "consent_id": consent_id, "duration_hours": 2},
        headers=headers,
    )
    await client.post(
        "/api/v1/location/gps",
        json={
            "session_id": sess.json()["id"],
            "device_id": device_id,
            "latitude": 12.9716,
            "longitude": 77.5946,
            "accuracy_meters": 6.0,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        },
        headers=headers,
    )

    # 3. Run unified investigation for domain with mocked DNS + RDAP + crt.sh
    fake_public = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
    fake_dns = {
        "domain": "example.com",
        "records": {"A": ["93.184.216.34"], "AAAA": [], "MX": [], "NS": [], "TXT": [], "CNAME": [], "SOA": []},
        "spf": [],
        "dmarc": [],
        "errors": {},
        "queried_at": datetime.now(timezone.utc).isoformat(),
    }
    with patch("app.services.osint.dns.provider._resolve_all_dns", return_value=fake_dns):
        with patch("app.utils.ssrf_client.socket.getaddrinfo", return_value=fake_public):
            with respx.mock(assert_all_mocked=False) as router:
                router.get("https://93.184.216.34:443/domain/example.com").mock(
                    return_value=httpx.Response(200, text=json.dumps({"ldhName": "EXAMPLE.COM"}))
                )
                router.get("https://93.184.216.34:443/?q=example.com&output=json").mock(
                    return_value=httpx.Response(200, text=json.dumps([{"name_value": "example.com"}]))
                )
                inv_resp = await client.post(
                    "/api/v1/investigate",
                    json={
                        "input_type": "domain",
                        "value": "example.com",
                        "services": ["identity", "osint", "location", "ai"],
                        "options": {
                            "include_public_sources": True,
                            "include_authorized_location": True,
                            "generate_ai_report": True,
                        },
                    },
                    headers=headers,
                )

    assert inv_resp.status_code == 200
    inv = inv_resp.json()
    assert inv["status"] == "completed"
    assert len(inv["osint"]["findings"]) == 3
    assert inv["location"]["available"] is True
    assert inv["location"]["precision"] == "precise"
    assert inv["ai_analysis"]["summary"] != ""

    # 4. Generate formal AI Report from findings
    rep_resp = await client.post(
        "/api/v1/ai/report",
        json={
            "investigation_id": inv["investigation_id"],
            "title": "E2E Domain & Authorized Location Report",
            "identifiers_analyzed": [{"type": "domain", "value": "example.com"}],
            "findings": inv["osint"]["findings"],
            "location_context": inv["location"],
        },
        headers=headers,
    )
    assert rep_resp.status_code == 200

    # Verify AIReport and AuditLog persisted
    reports = (await db_session.execute(select(AIReport))).scalars().all()
    assert len(reports) == 1
    audits = (await db_session.execute(select(AuditLog))).scalars().all()
    assert len(audits) >= 5


def test_celery_worker_eager_osint_task_execution(tmp_path) -> None:
    """Verify Celery worker task executes OSINT job cleanly using sync SQLAlchemy session."""
    import os

    db_file = tmp_path / "celery_test.db"
    old_sync = os.environ.get("DATABASE_URL_SYNC")
    os.environ["DATABASE_URL_SYNC"] = f"sqlite:///{db_file}"
    from app.core.config import get_settings

    get_settings.cache_clear()
    dispose_sync_engine()

    engine = get_sync_engine()
    Base.metadata.create_all(bind=engine)
    try:
        with get_sync_db() as db:
            role = Role(name="PUBLIC_USER")
            db.add(role)
            db.flush()
            user = User(
                email="worker_test@example.com",
                username="worker_test",
                password_hash="hash",
                role_id=role.id,
            )
            db.add(user)
            db.flush()
            job = OsintJob(
                requesting_user_id=user.id,
                query_type="ip",
                normalized_input_hmac="0" * 64,
                normalized_input_encrypted=encrypt_sensitive("192.168.1.1"),
                selected_providers=["ip_rdap_geoip"],
                status="pending",
            )
            db.add(job)
            db.flush()
            job_id = job.id

        result = run_osint_job_task(job_id)
        assert result["status"] == "completed"
        assert result["finding_count"] == 1

        with get_sync_db() as db:
            findings = db.execute(
                select(IntelligenceResult).where(IntelligenceResult.osint_job_id == job_id)
            ).scalars().all()
            assert len(findings) == 1
    finally:
        Base.metadata.drop_all(bind=engine)
        dispose_sync_engine()
        if old_sync is not None:
            os.environ["DATABASE_URL_SYNC"] = old_sync
        get_settings.cache_clear()
