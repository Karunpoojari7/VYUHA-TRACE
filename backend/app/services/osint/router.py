"""OSINT Service FastAPI router."""

import asyncio
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import dns.resolver
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.async_database import get_async_db
from app.core.config import get_settings
from app.core.dependencies import get_current_user
from app.core.exceptions import ValidationError
from app.models.auth import User
from app.services.identity.schemas import IdentityResponse
from app.services.identity.service import IdentityService
from app.services.identity.validators import analyze_imei, analyze_ip, analyze_phone
from app.services.osint.schemas import (
    OsintCategoryLookupRequest,
    OsintJobCreateRequest,
    OsintJobResponse,
    OsintMobileLookupRequest,
    OsintSourceHealthItem,
    OsintSourcesHealthResponse,
)
from app.services.osint.service import OsintService
from app.utils.ssrf_client import safe_http_get

router = APIRouter(prefix="/osint", tags=["osint"])


async def _check_http_source(
    source_id: str,
    display_name: str,
    category: str,
    url: str,
    allowed_domain: str | list[str],
) -> OsintSourceHealthItem:
    started = time.perf_counter()
    checked_at = datetime.now(timezone.utc)
    domains = [allowed_domain] if isinstance(allowed_domain, str) else allowed_domain
    try:
        resp = await safe_http_get(
            url,
            allowed_domains=domains,
            timeout_seconds=4.0,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        is_up = 200 <= resp.status_code < 500
        return OsintSourceHealthItem(
            source_id=source_id,
            display_name=display_name,
            category=category,
            status="up" if is_up else "down",
            latency_ms=latency_ms,
            last_checked_utc=checked_at,
            details=f"HTTP {resp.status_code}" if is_up else f"HTTP {resp.status_code} from {allowed_domain}",
        )
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return OsintSourceHealthItem(
            source_id=source_id,
            display_name=display_name,
            category=category,
            status="down",
            latency_ms=latency_ms,
            last_checked_utc=checked_at,
            details=f"{type(exc).__name__}: {exc}",
        )


async def _check_dns_source() -> OsintSourceHealthItem:
    started = time.perf_counter()
    checked_at = datetime.now(timezone.utc)
    try:
        resolver = dns.resolver.Resolver()
        resolver.lifetime = 3.0
        await asyncio.to_thread(resolver.resolve, "example.com", "A")
        latency_ms = int((time.perf_counter() - started) * 1000)
        return OsintSourceHealthItem(
            source_id="dns_resolver",
            display_name="DNS Resolver (dnspython)",
            category="email",
            status="up",
            latency_ms=latency_ms,
            last_checked_utc=checked_at,
            details="Resolved public A record",
        )
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return OsintSourceHealthItem(
            source_id="dns_resolver",
            display_name="DNS Resolver (dnspython)",
            category="email",
            status="down",
            latency_ms=latency_ms,
            last_checked_utc=checked_at,
            details=f"{type(exc).__name__}: {exc}",
        )


@router.get("/sources/health", response_model=OsintSourcesHealthResponse)
async def get_osint_sources_health(
    current_user: User = Depends(get_current_user),
) -> OsintSourcesHealthResponse:
    """Perform live connectivity/configuration checks for OSINT providers."""
    del current_user  # authenticated access only
    settings = get_settings()
    now = datetime.now(timezone.utc)

    t0 = time.perf_counter()
    phone_ok = bool(analyze_phone("+919876543210", default_region="IN").get("is_valid"))
    phone_ms = int((time.perf_counter() - t0) * 1000)

    t1 = time.perf_counter()
    imei_ok = bool(analyze_imei("490154203237518").get("luhn_valid"))
    imei_ms = int((time.perf_counter() - t1) * 1000)

    geoip_configured = bool(settings.GEOIP_DB_PATH and Path(settings.GEOIP_DB_PATH).exists())
    geoip_item = OsintSourceHealthItem(
        source_id="maxmind_geolite2",
        display_name="MaxMind GeoLite2 DB",
        category="ip",
        check_type="config",
        status="up" if geoip_configured else "unconfigured",
        latency_ms=0 if geoip_configured else None,
        last_checked_utc=now,
        details="Local GeoLite2 database available" if geoip_configured else "GEOIP_DB_PATH not configured",
    )
    abuseipdb_item = OsintSourceHealthItem(
        source_id="abuseipdb",
        display_name="AbuseIPDB Reputation",
        category="ip",
        check_type="config",
        status="up" if os.getenv("ABUSEIPDB_API_KEY") else "unconfigured",
        latency_ms=None,
        last_checked_utc=now,
        details="API key configured" if os.getenv("ABUSEIPDB_API_KEY") else "ABUSEIPDB_API_KEY not configured",
    )
    greynoise_item = OsintSourceHealthItem(
        source_id="greynoise",
        display_name="GreyNoise Community",
        category="ip",
        check_type="config",
        status="up" if os.getenv("GREYNOISE_API_KEY") else "unconfigured",
        latency_ms=None,
        last_checked_utc=now,
        details="API key configured" if os.getenv("GREYNOISE_API_KEY") else "GREYNOISE_API_KEY not configured",
    )
    hibp_item = OsintSourceHealthItem(
        source_id="hibp_breach_check",
        display_name="Have I Been Pwned (v3)",
        category="email",
        check_type="config",
        status="up" if os.getenv("HIBP_API_KEY") else "unconfigured",
        latency_ms=None,
        last_checked_utc=now,
        details="API key configured" if os.getenv("HIBP_API_KEY") else "HIBP_API_KEY not configured",
    )
    otx_item = OsintSourceHealthItem(
        source_id="alienvault_otx",
        display_name="AlienVault OTX",
        category="ip",
        check_type="config",
        status="up" if os.getenv("OTX_API_KEY") else "unconfigured",
        latency_ms=None,
        last_checked_utc=now,
        details="API key configured" if os.getenv("OTX_API_KEY") else "OTX_API_KEY not configured",
    )

    dns_item, rdap_item, crt_item, shodan_item, tor_item, ripestat_item = await asyncio.gather(
        _check_dns_source(),
        _check_http_source(
            "rdap_org",
            "RDAP Registration (rdap.org)",
            "ip",
            "https://rdap.org/ip/1.1.1.1",
            [
                "rdap.org",
                "rdap.arin.net",
                "rdap.ripe.net",
                "rdap.apnic.net",
                "rdap.lacnic.net",
                "rdap.afrinic.net",
            ],
        ),
        _check_http_source(
            "crt_sh",
            "Certificate Transparency (crt.sh)",
            "domain",
            "https://crt.sh/",
            "crt.sh",
        ),
        _check_http_source(
            "shodan_internetdb",
            "Shodan InternetDB",
            "ip",
            "https://internetdb.shodan.io/1.1.1.1",
            "internetdb.shodan.io",
        ),
        _check_http_source(
            "tor_exit_list",
            "Tor Project Exit List",
            "ip",
            "https://check.torproject.org/torbulkexitlist",
            "check.torproject.org",
        ),
        _check_http_source(
            "ripestat",
            "RIPEstat Network Info",
            "ip",
            "https://stat.ripe.net/data/network-info/data.json?resource=1.1.1.1",
            "stat.ripe.net",
        ),
    )

    sources = [
        OsintSourceHealthItem(
            source_id="phonenumbers",
            display_name="Numbering Plan (libphonenumber)",
            category="mobile",
            check_type="local",
            status="up" if phone_ok else "down",
            latency_ms=phone_ms,
            last_checked_utc=now,
            details="Local library parser ready (offline)",
        ),
        OsintSourceHealthItem(
            source_id="imei_tac_luhn",
            display_name="IMEI Luhn & TAC Analyzer",
            category="imei",
            check_type="local",
            status="up" if imei_ok else "down",
            latency_ms=imei_ms,
            last_checked_utc=now,
            details="Local GSMA Luhn & TAC parser ready (offline)",
        ),
        dns_item,
        rdap_item,
        crt_item,
        shodan_item,
        tor_item,
        ripestat_item,
        geoip_item,
        abuseipdb_item,
        greynoise_item,
        otx_item,
        hibp_item,
    ]
    down_count = sum(1 for s in sources if s.status == "down")
    unconf_count = sum(1 for s in sources if s.status == "unconfigured")
    if down_count == 0 and unconf_count == 0:
        overall = "healthy"
    else:
        parts = []
        if down_count:
            parts.append(f"{down_count} down")
        if unconf_count:
            parts.append(f"{unconf_count} unconfigured")
        overall = f"degraded ({', '.join(parts)})"
    return OsintSourcesHealthResponse(
        checked_at_utc=now,
        overall_status=overall,
        sources=sources,
    )


@router.post("/mobile", response_model=IdentityResponse)
async def osint_mobile_lookup(
    body: OsintMobileLookupRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> IdentityResponse:
    """Focused Mobile/Phone OSINT lookup (numbering plan metadata only)."""
    return await IdentityService(db).investigate_phone(
        user_id=current_user.id,
        user_role=current_user.role_name,
        phone_number=body.value,
        default_region=body.default_region,
    )


@router.post("/imei", response_model=IdentityResponse)
async def osint_imei_lookup(
    body: OsintCategoryLookupRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> IdentityResponse:
    """Focused IMEI OSINT lookup (Luhn checksum & TAC prefix metadata only)."""
    return await IdentityService(db).investigate_imei(
        user_id=current_user.id,
        user_role=current_user.role_name,
        imei=body.value,
    )


@router.post("/ip", response_model=OsintJobResponse)
async def osint_ip_lookup(
    body: OsintCategoryLookupRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> OsintJobResponse:
    """Focused IP OSINT lookup (public IPs only: ASN, PTR, RDAP, Shodan InternetDB, Tor, cloud/anycast)."""
    ip_info = analyze_ip(body.value)
    if not ip_info.get("is_valid"):
        raise ValidationError(f"Invalid IP address: {body.value!r}")
    if not ip_info.get("is_public"):
        raise ValidationError(
            f"Non-public IP address rejected: {ip_info.get('normalized', body.value)} is private/reserved."
        )
    return await OsintService(db).create_and_run_job(
        user_id=current_user.id,
        user_role=current_user.role_name,
        payload=OsintJobCreateRequest(
            query_type="ip",
            value=body.value,
            idempotency_key=body.idempotency_key,
            execute_sync=True,
        ),
    )


@router.post("/email", response_model=OsintJobResponse)
async def osint_email_lookup(
    body: OsintCategoryLookupRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> OsintJobResponse:
    """Focused Email OSINT lookup (syntax + public MX/SPF/DMARC DNS records)."""
    return await OsintService(db).create_and_run_job(
        user_id=current_user.id,
        user_role=current_user.role_name,
        payload=OsintJobCreateRequest(
            query_type="email",
            value=body.value,
            idempotency_key=body.idempotency_key,
            execute_sync=True,
        ),
    )


@router.post("/jobs", response_model=OsintJobResponse, status_code=status.HTTP_201_CREATED)
async def create_osint_job(
    payload: OsintJobCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> OsintJobResponse:
    svc = OsintService(db)
    return await svc.create_and_run_job(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )


@router.get("/jobs", response_model=list[OsintJobResponse])
async def list_osint_jobs(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[OsintJobResponse]:
    svc = OsintService(db)
    return await svc.list_jobs(user_id=current_user.id, limit=limit)


@router.get("/jobs/{job_id}", response_model=OsintJobResponse)
async def get_osint_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> OsintJobResponse:
    svc = OsintService(db)
    return await svc.get_job_status(user_id=current_user.id, job_id=job_id)


@router.post("/jobs/{job_id}/cancel", response_model=OsintJobResponse)
async def cancel_osint_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> OsintJobResponse:
    svc = OsintService(db)
    return await svc.cancel_job(
        user_id=current_user.id, user_role=current_user.role_name, job_id=job_id
    )
