"""Phase 4 tests for Unified Investigation Engine: correlation, partial failures, async Celery, cancel."""

import os
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.correlation import correlate_findings
from app.core.findings import ConfidenceLevel, FindingType, IntelligenceFinding, VerificationStatus
from app.core.security import encrypt_sensitive
from app.core.sync_database import dispose_sync_engine, get_sync_db, get_sync_engine
from app.models import Base, Investigation, Role, User
from app.workers.investigate_worker import run_investigation_task


async def _auth(client: AsyncClient, email: str, username: str) -> dict[str, str]:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "VeryStrongPassword!2026"},
    )
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "VeryStrongPassword!2026"},
    )
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_correlate_findings_preserves_supporting_ids() -> None:
    f_dns = IntelligenceFinding(
        finding_id="dns-1",
        finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
        source_name="dnspython_resolver",
        source_reference="dns:example.com",
        verification_status=VerificationStatus.VERIFIED,
        confidence_level=ConfidenceLevel.HIGH,
        data={"A": ["93.184.216.34"]},
    )
    f_rdap = IntelligenceFinding(
        finding_id="rdap-1",
        finding_type=FindingType.PROVIDER_REPORTED_INFO,
        source_name="rdap_org",
        source_reference="https://rdap.org/domain/example.com",
        verification_status=VerificationStatus.VERIFIED,
        confidence_level=ConfidenceLevel.HIGH,
        data={"ldhName": "EXAMPLE.COM"},
    )
    corrs = correlate_findings([f_dns, f_rdap], "inv-corr-1")
    assert len(corrs) == 1
    assert corrs[0].finding_type == FindingType.DERIVED_CONCLUSION
    assert corrs[0].supporting_finding_ids == ["dns-1", "rdap-1"]
    assert corrs[0].investigation_id == "inv-corr-1"


@pytest.mark.asyncio
async def test_single_service_and_partial_failure_isolation(client: AsyncClient) -> None:
    headers = await _auth(client, "p4_partial@example.com", "p4_partial")

    # Identity-only investigation
    r_id = await client.post(
        "/api/v1/investigate",
        json={
            "input_type": "imei",
            "value": "356938035643809",
            "services": ["identity"],
        },
        headers=headers,
    )
    assert r_id.status_code == 200
    b_id = r_id.json()
    assert b_id["status"] == "completed"
    assert b_id["service_statuses"]["identity"]["status"] == "completed"
    assert b_id["identity"]["findings"][0]["service_origin"] == "identity"

    # Partial failure: OSINT raises, Identity & AI still succeed -> partially_completed
    with patch(
        "app.api.investigate.OsintService.create_and_run_job",
        new=AsyncMock(side_effect=RuntimeError("Simulated OSINT outage")),
    ):
        r_part = await client.post(
            "/api/v1/investigate",
            json={
                "input_type": "ip",
                "value": "192.168.1.1",
                "services": ["identity", "osint", "ai"],
            },
            headers=headers,
        )
    assert r_part.status_code == 200
    b_part = r_part.json()
    assert b_part["status"] == "partially_completed"
    assert b_part["service_statuses"]["identity"]["status"] == "completed"
    assert b_part["service_statuses"]["osint"]["status"] == "failed"
    assert b_part["service_statuses"]["ai"]["status"] == "completed"


@pytest.mark.asyncio
async def test_honest_cancellation_on_completed_investigation(client: AsyncClient) -> None:
    headers = await _auth(client, "p4_cancel@example.com", "p4_cancel")
    r = await client.post(
        "/api/v1/investigate",
        json={"input_type": "imei", "value": "356938035643809", "services": ["identity"]},
        headers=headers,
    )
    inv_id = r.json()["investigation_id"]

    c = await client.post(f"/api/v1/investigate/{inv_id}/cancel", headers=headers)
    assert c.status_code == 200
    assert c.json()["status"] == "completed"
    assert "already completed" in c.json()["cancellation_note"]


def test_celery_investigate_worker_task(tmp_path) -> None:
    db_file = tmp_path / "inv_worker.db"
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
                email="inv_w@example.com",
                username="inv_w",
                password_hash="h",
                role_id=role.id,
            )
            db.add(user)
            db.flush()
            inv = Investigation(
                owner_user_id=user.id,
                input_type="ip",
                normalized_input_hmac="0" * 64,
                normalized_input_encrypted=encrypt_sensitive("192.168.1.5"),
                status="queued",
                result_json={},
            )
            db.add(inv)
            db.flush()
            inv_id = inv.id

        res = run_investigation_task(
            inv_id,
            ["identity", "osint", "ai"],
            {"include_public_sources": True, "include_authorized_location": False, "generate_ai_report": True},
        )
        assert res["status"] == "completed"

        with get_sync_db() as db:
            saved = db.execute(select(Investigation).where(Investigation.id == inv_id)).scalar_one()
            assert saved.status == "completed"
            assert saved.result_json["service_statuses"]["identity"]["status"] == "completed"
            assert saved.result_json["service_statuses"]["osint"]["status"] == "completed"
            assert saved.result_json["service_statuses"]["ai"]["status"] == "completed"
            assert len(saved.result_json["correlations"]) >= 1
    finally:
        Base.metadata.drop_all(bind=engine)
        dispose_sync_engine()
        if old_sync is not None:
            os.environ["DATABASE_URL_SYNC"] = old_sync
        get_settings.cache_clear()
