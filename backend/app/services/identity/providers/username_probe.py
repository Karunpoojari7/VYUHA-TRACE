"""Controlled public profile URL checker for configurable platform allowlists."""

from dataclasses import dataclass
from typing import Any

import httpx

DEFAULT_PLATFORM_ALLOWLIST: dict[str, str] = {
    "github": "https://github.com/{username}",
    "gitlab": "https://gitlab.com/{username}",
    "reddit": "https://www.reddit.com/user/{username}/about.json",
    "devto": "https://dev.to/{username}",
}


@dataclass(frozen=True)
class ProfileCheckResult:
    platform: str
    url: str
    status: str  # found | not_found | rate_limited | error
    http_status: int | None
    confidence: str


async def check_public_username_profiles(
    username: str,
    platforms: list[str] | None = None,
    timeout_seconds: float = 5.0,
) -> list[ProfileCheckResult]:
    """Check public profile URLs against an allowlist without bypassing auth or CAPTCHAs."""
    selected = platforms or list(DEFAULT_PLATFORM_ALLOWLIST.keys())
    results: list[ProfileCheckResult] = []

    headers = {"User-Agent": "VYUHA-TRACE-OSINT/0.1 (Authorized Public Check)"}
    async with httpx.AsyncClient(
        timeout=timeout_seconds,
        follow_redirects=False,
        headers=headers,
    ) as client:
        for platform in selected:
            key = platform.lower().strip()
            template = DEFAULT_PLATFORM_ALLOWLIST.get(key)
            if not template:
                results.append(
                    ProfileCheckResult(
                        platform=key,
                        url="",
                        status="not_allowlisted",
                        http_status=None,
                        confidence="UNVERIFIED",
                    )
                )
                continue

            url = template.format(username=username)
            try:
                resp = await client.get(url)
                if resp.status_code == 200:
                    status = "found"
                    conf = "MEDIUM"
                elif resp.status_code == 404:
                    status = "not_found"
                    conf = "HIGH"
                elif resp.status_code in (429, 403):
                    status = "rate_limited"
                    conf = "UNVERIFIED"
                else:
                    status = "inconclusive"
                    conf = "LOW"
                results.append(
                    ProfileCheckResult(
                        platform=key,
                        url=url,
                        status=status,
                        http_status=resp.status_code,
                        confidence=conf,
                    )
                )
            except httpx.HTTPError:
                results.append(
                    ProfileCheckResult(
                        platform=key,
                        url=url,
                        status="error",
                        http_status=None,
                        confidence="UNVERIFIED",
                    )
                )

    return results
