"""Phase 5 security tests for SSRF and DNS rebinding defenses."""

import socket
from unittest.mock import patch

import httpx
import pytest
import respx

from app.core.exceptions import SSRFBlockedError
from app.utils.ssrf_client import safe_http_get, validate_and_resolve_url


@pytest.mark.parametrize(
    "blocked_url",
    [
        "http://localhost/admin",
        "http://127.0.0.1/admin",
        "http://[::1]/admin",
        "http://[::ffff:127.0.0.1]/admin",
        "http://10.0.0.1/internal",
        "http://172.16.0.5/internal",
        "http://192.168.1.1/router",
        "http://169.254.1.1/",
        "http://[fe80::1]/",
        "http://169.254.169.254/latest/meta-data/",
        "http://metadata.google.internal/computeMetadata/v1/",
        "file:///etc/passwd",
        "ftp://example.com/file",
        "http://user:pass@example.com/",
        "https://example.com:22/",
        "",
        "not-a-url",
    ],
)
def test_ssrf_blocks_dangerous_urls(blocked_url: str) -> None:
    with pytest.raises(SSRFBlockedError):
        validate_and_resolve_url(blocked_url)


def test_dns_rebinding_resolution_to_private_ip_blocked() -> None:
    fake_addrinfo = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))]
    with patch("app.utils.ssrf_client.socket.getaddrinfo", return_value=fake_addrinfo):
        with pytest.raises(SSRFBlockedError):
            validate_and_resolve_url("https://rebind.attacker.example/data")


@pytest.mark.asyncio
async def test_redirect_to_metadata_is_blocked() -> None:
    fake_public = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]

    with patch("app.utils.ssrf_client.socket.getaddrinfo", return_value=fake_public):
        with respx.mock(assert_all_mocked=False) as router:
            router.get("https://93.184.216.34:443/start").mock(
                return_value=httpx.Response(
                    302, headers={"Location": "http://169.254.169.254/latest/meta-data/"}
                )
            )
            with pytest.raises(SSRFBlockedError):
                await safe_http_get("https://example.com/start")


@pytest.mark.asyncio
async def test_redirect_loop_is_blocked() -> None:
    fake_public = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]

    with patch("app.utils.ssrf_client.socket.getaddrinfo", return_value=fake_public):
        with respx.mock(assert_all_mocked=False) as router:
            router.get("https://93.184.216.34:443/a").mock(
                return_value=httpx.Response(302, headers={"Location": "https://example.com/b"})
            )
            router.get("https://93.184.216.34:443/b").mock(
                return_value=httpx.Response(302, headers={"Location": "https://example.com/a"})
            )
            with pytest.raises(SSRFBlockedError, match="Redirect loop"):
                await safe_http_get("https://example.com/a")


@pytest.mark.asyncio
async def test_dns_change_between_hops_is_revalidated() -> None:
    call_count = {"n": 0}

    def dynamic_dns(host: str, port: int, type: int = 0):  # noqa: A002
        call_count["n"] += 1
        if call_count["n"] == 1:
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]
        # Second hop DNS changes to internal 10.0.0.5
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", port))]

    with patch("app.utils.ssrf_client.socket.getaddrinfo", side_effect=dynamic_dns):
        with respx.mock(assert_all_mocked=False) as router:
            router.get("https://93.184.216.34:443/hop1").mock(
                return_value=httpx.Response(302, headers={"Location": "https://rebind.example/hop2"})
            )
            with pytest.raises(SSRFBlockedError):
                await safe_http_get("https://example.com/hop1")
