"""SSRF and DNS-rebinding-resistant outbound HTTP client.

Security controls:
- Rejects non-HTTP(S) schemes, malformed URLs, and disallowed ports.
- Blocks loopback, private, link-local (cloud metadata 169.254.169.254), CGNAT, multicast, reserved,
  unspecified, and IPv4-mapped IPv6 addresses.
- Resolves DNS once per hop and pins the validated IP directly to the socket/request
  with explicit Host header and TLS SNI hostname verification to prevent DNS rebinding (TOCTOU).
- Disables automatic redirects and independently validates every redirect destination.
- Enforces connection/read timeouts and maximum response byte limits.
"""

import ipaddress
import socket
from collections.abc import Sequence
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import httpx

from app.core.config import get_settings
from app.core.exceptions import SSRFBlockedError

_CGNAT_NET = ipaddress.IPv4Network("100.64.0.0/10")
_BLOCKED_HOSTNAMES = frozenset({
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata.goog",
    "169.254.169.254",
})


def is_ip_blocked(ip_str: str) -> bool:
    """Return True if the IP address is private, loopback, link-local, metadata, or reserved."""
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return True

    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        ip_obj = ip_obj.ipv4_mapped

    if (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    ):
        return True

    if isinstance(ip_obj, ipaddress.IPv4Address) and ip_obj in _CGNAT_NET:
        return True

    return False


def validate_and_resolve_url(
    url: str,
    *,
    allowed_ports: Sequence[int] | None = None,
    allowed_domains: Sequence[str] | None = None,
) -> tuple[str, str, int, str]:
    """Validate URL syntax, port, domain allowlist, and resolve to a safe pinned IP.

    Returns: (scheme, hostname, port, pinned_ip)
    """
    if not url or not isinstance(url, str):
        raise SSRFBlockedError("Empty or invalid URL")

    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise SSRFBlockedError(f"Disallowed URL scheme: {parsed.scheme!r}")
    if not parsed.hostname or parsed.username or parsed.password:
        raise SSRFBlockedError("Malformed URL or disallowed credentials in URL")

    hostname = parsed.hostname.lower().rstrip(".")
    if hostname in _BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
        raise SSRFBlockedError(f"Blocked internal hostname: {hostname}")

    if allowed_domains is not None:
        allowed_set = {d.lower().lstrip(".") for d in allowed_domains}
        if not any(hostname == d or hostname.endswith(f".{d}") for d in allowed_set):
            raise SSRFBlockedError(f"Hostname {hostname} is not in outbound domain allowlist")

    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    ports = set(allowed_ports or get_settings().OUTBOUND_HTTP_ALLOWED_PORTS)
    if port not in ports:
        raise SSRFBlockedError(f"Disallowed outbound port: {port}")

    # Check if hostname is already an IP literal
    try:
        ip_literal = ipaddress.ip_address(hostname)
        if is_ip_blocked(str(ip_literal)):
            raise SSRFBlockedError(f"Blocked IP address: {hostname}")
        return parsed.scheme, hostname, port, str(ip_literal)
    except ValueError:
        pass

    try:
        addr_info = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SSRFBlockedError(f"DNS resolution failed for {hostname}") from exc

    if not addr_info:
        raise SSRFBlockedError(f"No DNS records returned for {hostname}")

    candidate_ips: list[str] = []
    for entry in addr_info:
        ip_addr = entry[4][0]
        if is_ip_blocked(ip_addr):
            raise SSRFBlockedError(f"Hostname {hostname} resolved to blocked IP {ip_addr}")
        candidate_ips.append(ip_addr)

    return parsed.scheme, hostname, port, candidate_ips[0]


@dataclass
class SafeHTTPResponse:
    status_code: int
    url: str
    headers: dict[str, str]
    content: bytes

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")


async def safe_http_get(
    url: str,
    *,
    allowed_domains: Sequence[str] | None = None,
    timeout_seconds: float | None = None,
    max_bytes: int | None = None,
    max_redirects: int | None = None,
    headers: dict[str, str] | None = None,
    client: httpx.AsyncClient | None = None,
) -> SafeHTTPResponse:
    """Perform an SSRF-safe HTTP GET with IP pinning, TLS SNI preservation, and manual redirect validation."""
    settings = get_settings()
    timeout = timeout_seconds if timeout_seconds is not None else settings.OUTBOUND_HTTP_TIMEOUT_SECONDS
    byte_limit = max_bytes if max_bytes is not None else settings.OUTBOUND_HTTP_MAX_BYTES
    redirect_limit = max_redirects if max_redirects is not None else settings.OUTBOUND_HTTP_MAX_REDIRECTS

    current_url = url
    visited: set[str] = set()
    req_headers = {"User-Agent": "VYUHA-TRACE-OSINT/0.1"}
    if headers:
        req_headers.update(headers)

    owns_client = client is None
    if owns_client:
        client = httpx.AsyncClient(timeout=timeout, follow_redirects=False)

    assert client is not None
    try:
        for _hop in range(redirect_limit + 1):
            if current_url in visited:
                raise SSRFBlockedError("Redirect loop detected")
            visited.add(current_url)

            scheme, hostname, port, pinned_ip = validate_and_resolve_url(
                current_url,
                allowed_domains=allowed_domains,
            )

            parsed = urlparse(current_url)
            ip_host = f"[{pinned_ip}]" if ":" in pinned_ip else pinned_ip
            path_and_query = parsed.path or "/"
            if parsed.query:
                path_and_query = f"{path_and_query}?{parsed.query}"

            pinned_url = f"{scheme}://{ip_host}:{port}{path_and_query}"
            hop_headers = dict(req_headers)
            hop_headers["Host"] = hostname if (
                (scheme == "http" and port == 80) or (scheme == "https" and port == 443)
            ) else f"{hostname}:{port}"

            extensions = {"sni_hostname": hostname} if scheme == "https" else {}

            async with client.stream(
                "GET",
                pinned_url,
                headers=hop_headers,
                extensions=extensions,
            ) as resp:
                if resp.status_code in (301, 302, 303, 307, 308):
                    location = resp.headers.get("location")
                    if not location:
                        raise SSRFBlockedError("Redirect response missing Location header")
                    current_url = urljoin(current_url, location)
                    continue

                chunks: list[bytes] = []
                total = 0
                async for chunk in resp.aiter_bytes():
                    total += len(chunk)
                    if total > byte_limit:
                        raise SSRFBlockedError("Outbound response exceeded maximum allowed size")
                    chunks.append(chunk)

                return SafeHTTPResponse(
                    status_code=resp.status_code,
                    url=current_url,
                    headers={k.lower(): v for k, v in resp.headers.items()},
                    content=b"".join(chunks),
                )

        raise SSRFBlockedError("Maximum redirect hops exceeded")
    finally:
        if owns_client:
            await client.aclose()
