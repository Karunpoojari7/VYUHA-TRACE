"""Phase 3 tests for Identity Service: phone, email, username, IP, IMEI."""

from unittest.mock import patch

import httpx
import pytest
import respx
from httpx import AsyncClient

from app.services.identity.validators import (
    analyze_email,
    analyze_imei,
    analyze_ip,
    analyze_phone,
    normalize_username,
)


def test_phone_validation() -> None:
    res = analyze_phone("+919876543210", default_region="IN")
    assert res["is_valid"] is True
    assert res["country_code"] == 91
    assert res["normalized"] == "+919876543210"

    bad = analyze_phone("123", default_region="IN")
    assert bad["is_valid"] is False


def test_email_validation_with_mocked_dns() -> None:
    fake_dns = {
        "mx_records": [{"preference": 10, "exchange": "mail.example.com"}],
        "has_mx": True,
        "spf_records": ["v=spf1 -all"],
        "has_spf": True,
        "dmarc_records": ["v=DMARC1; p=reject;"],
        "has_dmarc": True,
        "dns_notes": [],
    }
    with patch("app.services.identity.validators._query_dns_records", return_value=fake_dns):
        res = analyze_email("  Alice@Example.COM ", check_dns=True)
    assert res["is_valid"] is True
    assert res["domain"] == "example.com"
    assert res["dns"]["has_mx"] is True
    assert res["dns"]["has_dmarc"] is True

    bad = analyze_email("not-an-email", check_dns=False)
    assert bad["is_valid"] is False


def test_username_normalization() -> None:
    res = normalize_username("  @Alice_Dev.01 ")
    assert res["is_valid"] is True
    assert res["normalized"] == "alice_dev.01"

    bad = normalize_username("invalid user!!")
    assert bad["is_valid"] is False


def test_ip_classification() -> None:
    v4_pub = analyze_ip("8.8.8.8")
    assert v4_pub["is_valid"] is True
    assert v4_pub["version"] == 4
    assert v4_pub["is_public"] is True

    v4_priv = analyze_ip("192.168.1.1")
    assert v4_priv["is_valid"] is True
    assert v4_priv["is_private"] is True
    assert v4_priv["is_public"] is False

    v6_loop = analyze_ip("::1")
    assert v6_loop["is_valid"] is True
    assert v6_loop["version"] == 6
    assert v6_loop["is_loopback"] is True
    assert v6_loop["is_public"] is False


def test_imei_format_and_luhn() -> None:
    # Valid 15-digit IMEI (356938035643809 passes Luhn)
    valid = analyze_imei("35693803-564380-9")
    assert valid["is_valid"] is True
    assert valid["format_valid"] is True
    assert valid["luhn_valid"] is True
    assert valid["tac"] == "35693803"

    # Bad Luhn check digit
    bad_luhn = analyze_imei("356938035643800")
    assert bad_luhn["is_valid"] is False
    assert bad_luhn["format_valid"] is True
    assert bad_luhn["luhn_valid"] is False

    # Bad length
    bad_len = analyze_imei("12345")
    assert bad_len["is_valid"] is False
    assert bad_len["format_valid"] is False


async def _get_auth_headers(client: AsyncClient) -> dict[str, str]:
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "idtester@example.com",
            "username": "idtester",
            "password": "VeryStrongPassword!2026",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "idtester@example.com", "password": "VeryStrongPassword!2026"},
    )
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_identity_endpoints_end_to_end(client: AsyncClient) -> None:
    headers = await _get_auth_headers(client)

    # Phone
    r_phone = await client.post(
        "/api/v1/identity/phone",
        json={"phone_number": "+919876543210"},
        headers=headers,
    )
    assert r_phone.status_code == 200
    assert r_phone.json()["is_valid"] is True

    # Email (DNS disabled for offline deterministic test)
    r_email = await client.post(
        "/api/v1/identity/email",
        json={"email": "user@example.com", "check_dns": False},
        headers=headers,
    )
    assert r_email.status_code == 200
    assert r_email.json()["metadata"]["domain"] == "example.com"

    # Username (mocked HTTPX via respx)
    with respx.mock(assert_all_mocked=False) as router:
        router.get("https://github.com/octocat").mock(return_value=httpx.Response(200))
        router.get("https://gitlab.com/octocat").mock(return_value=httpx.Response(404))
        r_user = await client.post(
            "/api/v1/identity/username",
            json={"username": "@Octocat", "platforms": ["github", "gitlab"]},
            headers=headers,
        )
    assert r_user.status_code == 200
    checks = {c["platform"]: c["status"] for c in r_user.json()["metadata"]["platform_checks"]}
    assert checks["github"] == "found"
    assert checks["gitlab"] == "not_found"

    # IP
    r_ip = await client.post(
        "/api/v1/identity/ip",
        json={"ip_address": "10.0.0.1"},
        headers=headers,
    )
    assert r_ip.status_code == 200
    assert r_ip.json()["metadata"]["is_private"] is True

    # IMEI
    r_imei = await client.post(
        "/api/v1/identity/imei",
        json={"imei": "356938035643809"},
        headers=headers,
    )
    assert r_imei.status_code == 200
    assert r_imei.json()["is_valid"] is True
    assert r_imei.json()["metadata"]["tac"] == "35693803"
