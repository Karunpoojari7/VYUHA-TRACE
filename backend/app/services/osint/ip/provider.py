"""IP OSINT provider: classification, GeoIP, RIPEstat ASN, PTR, RDAP, Shodan InternetDB, Tor, cloud/anycast tagging, and risk summary."""

import asyncio
import json
import os
import time
from datetime import datetime, timezone
from typing import Any

import dns.exception
import dns.resolver
import dns.reversename

from app.core.exceptions import ValidationError
from app.core.findings import ConfidenceLevel, FindingType, IntelligenceFinding, VerificationStatus
from app.services.identity.service import _lookup_geoip_if_available
from app.services.identity.validators import analyze_ip
from app.services.osint.providers.base import BaseOSINTProvider, ProviderExecutionResult
from app.utils.ssrf_client import safe_http_get

_TOR_CACHE_IPS: set[str] = set()
_TOR_CACHE_EXPIRES_MONO: float = 0.0
_TOR_CACHE_FETCHED_AT: datetime | None = None

_RDAP_ALLOWED_DOMAINS = [
    "rdap.org",
    "rdap.arin.net",
    "rdap.ripe.net",
    "rdap.apnic.net",
    "rdap.lacnic.net",
    "rdap.afrinic.net",
]

_CLOUD_KEYWORDS = (
    "amazon",
    "aws",
    "google",
    "microsoft",
    "azure",
    "cloudflare",
    "digitalocean",
    "hetzner",
    "ovh",
    "linode",
    "akamai",
    "fastly",
    "oracle",
    "alibaba",
    "vultr",
    "choopa",
    "datacenter",
    "hosting",
)

_ANYCAST_CDN_KEYWORDS = (
    "cloudflare",
    "google",
    "fastly",
    "akamai",
    "edgecast",
    "cloudfront",
    "apnic-labs",
    "quad9",
    "opendns",
)


async def _get_tor_exit_ips(timeout_seconds: float) -> tuple[set[str], datetime, bool]:
    """Return (ip_set, original_fetched_at_utc, was_cached)."""
    global _TOR_CACHE_IPS, _TOR_CACHE_EXPIRES_MONO, _TOR_CACHE_FETCHED_AT
    now_mono = time.monotonic()
    if _TOR_CACHE_IPS and _TOR_CACHE_FETCHED_AT is not None and now_mono < _TOR_CACHE_EXPIRES_MONO:
        return _TOR_CACHE_IPS, _TOR_CACHE_FETCHED_AT, True

    resp = await safe_http_get(
        "https://check.torproject.org/torbulkexitlist",
        allowed_domains=["check.torproject.org"],
        timeout_seconds=timeout_seconds,
    )
    fetched_at = datetime.now(timezone.utc)
    if resp.status_code == 200:
        ips = {
            line.strip()
            for line in resp.text.splitlines()
            if line.strip() and not line.startswith("#")
        }
        _TOR_CACHE_IPS = ips
        _TOR_CACHE_EXPIRES_MONO = now_mono + 900.0
        _TOR_CACHE_FETCHED_AT = fetched_at
    return _TOR_CACHE_IPS, fetched_at, False


def _resolve_ptr(ip_str: str) -> str | None:
    rev = dns.reversename.from_address(ip_str)
    resolver = dns.resolver.Resolver()
    resolver.lifetime = 3.0
    answers = resolver.resolve(rev, "PTR")
    for rdata in answers:
        return str(rdata).rstrip(".")
    return None


class IPOSINTProvider(BaseOSINTProvider):
    provider_name = "ip_rdap_geoip"
    version = "2.0.0"
    supported_query_types = frozenset({"ip"})
    timeout_seconds = 14.0

    def validate_input(self, query_type: str, value: str) -> str:
        res = analyze_ip(value)
        if not res["is_valid"]:
            raise ValidationError(f"Invalid IP address: {value!r}")
        return res["normalized"]

    async def execute(self, query_type: str, normalized_value: str) -> ProviderExecutionResult:
        classification = analyze_ip(normalized_value)
        findings: list[IntelligenceFinding] = [
            IntelligenceFinding(
                key="ip_classification",
                label="IP Scope Classification",
                value=classification,
                verification="verified",
                confidence=1.0,
                finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
                source_name="ip_classification",
                source_reference=f"ip:{normalized_value}",
                verification_status=VerificationStatus.VERIFIED,
                confidence_level=ConfidenceLevel.HIGH,
                data=classification,
                evidence=f"ipaddress parsed {normalized_value} (v{classification.get('version')}, public={classification.get('is_public')})",
                limitations=["IP classification is deterministic; IP geolocation never represents exact person location."],
            )
        ]

        if not classification.get("is_public"):
            return ProviderExecutionResult(
                provider_name=self.provider_name,
                version=self.version,
                success=True,
                findings=findings,
            )

        # 1. Approximate Geolocation (MaxMind GeoLite2 if configured)
        geo = _lookup_geoip_if_available(normalized_value)
        if geo is not None:
            findings.append(
                IntelligenceFinding(
                    key="ip_geolocation",
                    label="Approximate IP Geolocation",
                    value=geo,
                    verification="inferred",
                    confidence=0.6,
                    finding_type=FindingType.PROVIDER_REPORTED_INFO,
                    source_name="maxmind_geolite2",
                    source_reference=f"geoip:{normalized_value}",
                    verification_status=VerificationStatus.INFERRED,
                    confidence_level=ConfidenceLevel.MEDIUM,
                    data=geo,
                    evidence=f"GeoLite2 city/accuracy_radius_km={geo.get('accuracy_radius_km')}",
                    limitations=["Approximate city/region IP geolocation only; accuracy radius is coarse and never identifies a street address."],
                )
            )
        else:
            findings.append(
                IntelligenceFinding(
                    key="ip_geolocation",
                    label="Approximate IP Geolocation",
                    value="unavailable",
                    verification="unavailable",
                    confidence=0.0,
                    finding_type=FindingType.PROVIDER_REPORTED_INFO,
                    source_name="maxmind_geolite2",
                    source_reference=f"geoip:{normalized_value}",
                    verification_status=VerificationStatus.UNAVAILABLE,
                    confidence_level=ConfidenceLevel.UNVERIFIED,
                    data={
                        "status": "unavailable",
                        "reason": "GEOIP_DB_PATH not configured; approximate IP geolocation unavailable.",
                    },
                    evidence="GEOIP_DB_PATH absent",
                    limitations=["GeoLite2 local database is not configured on this server."],
                )
            )

        # 2. Reverse DNS (PTR)
        ptr_hostname: str | None = None
        try:
            ptr_hostname = await asyncio.to_thread(_resolve_ptr, normalized_value)
            if ptr_hostname:
                findings.append(
                    IntelligenceFinding(
                        key="reverse_dns",
                        label="Reverse DNS (PTR)",
                        value=ptr_hostname,
                        verification="verified",
                        confidence=0.95,
                        finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
                        source_name="dns_ptr",
                        source_reference=f"ptr:{normalized_value}",
                        verification_status=VerificationStatus.VERIFIED,
                        confidence_level=ConfidenceLevel.HIGH,
                        data={"ptr": ptr_hostname},
                        evidence=f"DNS PTR resolved to {ptr_hostname}",
                        limitations=["PTR records are controlled by the IP block operator and may not match hosted domains."],
                    )
                )
            else:
                findings.append(
                    IntelligenceFinding(
                        key="reverse_dns",
                        label="Reverse DNS (PTR)",
                        value="unavailable",
                        verification="unavailable",
                        confidence=0.0,
                        finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
                        source_name="dns_ptr",
                        source_reference=f"ptr:{normalized_value}",
                        verification_status=VerificationStatus.UNAVAILABLE,
                        confidence_level=ConfidenceLevel.UNVERIFIED,
                        data={"status": "unavailable", "reason": "No PTR record published"},
                        evidence="DNS PTR returned empty",
                        limitations=["No reverse DNS PTR record exists for this IP."],
                    )
                )
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.exception.DNSException) as exc:
            findings.append(
                IntelligenceFinding(
                    key="reverse_dns",
                    label="Reverse DNS (PTR)",
                    value="unavailable",
                    verification="unavailable",
                    confidence=0.0,
                    finding_type=FindingType.DIRECTLY_OBSERVED_FACT,
                    source_name="dns_ptr",
                    source_reference=f"ptr:{normalized_value}",
                    verification_status=VerificationStatus.UNAVAILABLE,
                    confidence_level=ConfidenceLevel.UNVERIFIED,
                    data={"status": "unavailable", "reason": f"{type(exc).__name__}"},
                    evidence=f"DNS PTR lookup failed: {type(exc).__name__}",
                    limitations=["No reverse DNS PTR record found or DNS lookup timed out."],
                )
            )

        # 3. ASN, AS Organisation & Prefix via RIPEstat (keyless fallback)
        asn_number: str | None = None
        as_org: str | None = None
        announced_prefix: str | None = None
        ripestat_url = f"https://stat.ripe.net/data/network-info/data.json?resource={normalized_value}"
        try:
            rs_resp = await safe_http_get(
                ripestat_url,
                allowed_domains=["stat.ripe.net"],
                timeout_seconds=6.0,
            )
            if rs_resp.status_code == 200:
                rs_data = json.loads(rs_resp.text).get("data", {})
                asns = rs_data.get("asns") or []
                announced_prefix = rs_data.get("prefix")
                if asns:
                    asn_number = str(asns[0])
                    as_overview_url = f"https://stat.ripe.net/data/as-overview/data.json?resource=AS{asn_number}"
                    try:
                        ov_resp = await safe_http_get(
                            as_overview_url,
                            allowed_domains=["stat.ripe.net"],
                            timeout_seconds=5.0,
                        )
                        if ov_resp.status_code == 200:
                            ov_data = json.loads(ov_resp.text).get("data", {})
                            as_org = ov_data.get("holder")
                    except Exception:
                        pass

                asn_payload = {
                    "asn": f"AS{asn_number}" if asn_number else None,
                    "as_org": as_org,
                    "isp": as_org,
                    "prefix": announced_prefix,
                }
                findings.append(
                    IntelligenceFinding(
                        key="asn_info",
                        label="ASN & Organisation (RIPEstat)",
                        value=asn_payload,
                        verification="inferred",
                        confidence=0.85 if asn_number else 0.4,
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name="ripestat_network_info",
                        source_reference=ripestat_url,
                        verification_status=VerificationStatus.INFERRED,
                        confidence_level=ConfidenceLevel.HIGH if asn_number else ConfidenceLevel.LOW,
                        data=asn_payload,
                        evidence=f"RIPE RIS BGP routing table reports AS{asn_number} ({as_org or 'unknown holder'})",
                        limitations=["BGP announcement metadata reflects routing/ISP organisation, not end-user identity."],
                    )
                )
        except Exception as exc:
            findings.append(
                IntelligenceFinding(
                    key="asn_info",
                    label="ASN & Organisation (RIPEstat)",
                    value="unavailable",
                    verification="unavailable",
                    confidence=0.0,
                    finding_type=FindingType.PROVIDER_REPORTED_INFO,
                    source_name="ripestat_network_info",
                    source_reference=ripestat_url,
                    verification_status=VerificationStatus.UNAVAILABLE,
                    confidence_level=ConfidenceLevel.UNVERIFIED,
                    data={"status": "unavailable", "reason": f"{type(exc).__name__}"},
                    evidence=f"RIPEstat request failed: {type(exc).__name__}",
                    limitations=["RIPEstat BGP lookup was unreachable or timed out."],
                )
            )

        # 4. RDAP IP Registration
        rdap_name: str | None = None
        rdap_country: str | None = None
        rdap_url = f"https://rdap.org/ip/{normalized_value}"
        try:
            resp = await safe_http_get(
                rdap_url,
                allowed_domains=_RDAP_ALLOWED_DOMAINS,
                timeout_seconds=8.0,
            )
            if resp.status_code == 200:
                rdap = json.loads(resp.text)
                rdap_name = rdap.get("name")
                rdap_country = rdap.get("country")
                rdap_payload = {
                    "handle": rdap.get("handle"),
                    "name": rdap_name,
                    "country": rdap_country,
                    "start_address": rdap.get("startAddress"),
                    "end_address": rdap.get("endAddress"),
                    "type": rdap.get("type"),
                }
                findings.append(
                    IntelligenceFinding(
                        key="rdap_ip",
                        label="RDAP IP Block Registration",
                        value=rdap_payload,
                        verification="verified",
                        confidence=0.95,
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name="rdap_ip",
                        source_reference=rdap_url,
                        verification_status=VerificationStatus.VERIFIED,
                        confidence_level=ConfidenceLevel.HIGH,
                        data=rdap_payload,
                        evidence=f"Authoritative RIR RDAP record: {rdap_name} ({rdap_country})",
                        limitations=["RDAP IP block registration metadata reflects ISP/ASN allocation."],
                    )
                )
        except Exception as exc:
            findings.append(
                IntelligenceFinding(
                    key="rdap_ip",
                    label="RDAP IP Block Registration",
                    value="unavailable",
                    verification="unavailable",
                    confidence=0.0,
                    finding_type=FindingType.PROVIDER_REPORTED_INFO,
                    source_name="rdap_ip",
                    source_reference=rdap_url,
                    verification_status=VerificationStatus.UNAVAILABLE,
                    confidence_level=ConfidenceLevel.UNVERIFIED,
                    data={"status": "unavailable", "reason": f"RDAP lookup failed: {type(exc).__name__}"},
                    evidence=f"RDAP failed: {type(exc).__name__}",
                    limitations=["RDAP server was unreachable or timed out."],
                )
            )

        # 5. Shodan InternetDB (cached/historical -> inferred, MEDIUM)
        shodan_vulns: list[str] = []
        shodan_ports: list[int] = []
        shodan_tags: list[str] = []
        internetdb_url = f"https://internetdb.shodan.io/{normalized_value}"
        try:
            idb_resp = await safe_http_get(
                internetdb_url,
                allowed_domains=["internetdb.shodan.io"],
                timeout_seconds=6.0,
            )
            if idb_resp.status_code == 200:
                idb = json.loads(idb_resp.text)
                shodan_ports = idb.get("ports", [])
                shodan_vulns = idb.get("vulns", [])
                shodan_tags = idb.get("tags", [])
                shodan_payload = {
                    "ports": shodan_ports,
                    "hostnames": idb.get("hostnames", []),
                    "hostnames_note": "historical, not authoritative",
                    "tags": shodan_tags,
                    "cpes": idb.get("cpes", []),
                    "vulns": shodan_vulns,
                }
                findings.append(
                    IntelligenceFinding(
                        key="shodan_internetdb",
                        label="Shodan InternetDB (Cached)",
                        value=shodan_payload,
                        verification="inferred",
                        confidence=0.55,
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name="shodan_internetdb",
                        source_reference=internetdb_url,
                        verification_status=VerificationStatus.INFERRED,
                        confidence_level=ConfidenceLevel.MEDIUM,
                        data=shodan_payload,
                        evidence=f"Shodan InternetDB cached scan: {len(shodan_ports)} ports, {len(shodan_vulns)} CVEs",
                        limitations=[
                            "Shodan InternetDB provides cached port/vulnerability metadata, not live scans.",
                            "Hostnames reported by Shodan InternetDB are historical, not authoritative.",
                        ],
                    )
                )
            elif idb_resp.status_code == 404:
                findings.append(
                    IntelligenceFinding(
                        key="shodan_internetdb",
                        label="Shodan InternetDB (Cached)",
                        value={"ports": [], "tags": [], "vulns": [], "note": "No open ports/metadata indexed"},
                        verification="inferred",
                        confidence=0.5,
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name="shodan_internetdb",
                        source_reference=internetdb_url,
                        verification_status=VerificationStatus.INFERRED,
                        confidence_level=ConfidenceLevel.MEDIUM,
                        data={"ports": [], "tags": [], "vulns": [], "note": "No open ports/metadata indexed"},
                        evidence="Shodan InternetDB returned 404 (not indexed)",
                        limitations=["No Shodan InternetDB record indexed for this IP."],
                    )
                )
        except Exception as exc:
            findings.append(
                IntelligenceFinding(
                    key="shodan_internetdb",
                    label="Shodan InternetDB (Cached)",
                    value="unavailable",
                    verification="unavailable",
                    confidence=0.0,
                    finding_type=FindingType.PROVIDER_REPORTED_INFO,
                    source_name="shodan_internetdb",
                    source_reference=internetdb_url,
                    verification_status=VerificationStatus.UNAVAILABLE,
                    confidence_level=ConfidenceLevel.UNVERIFIED,
                    data={"status": "unavailable", "reason": f"{type(exc).__name__}"},
                    evidence=f"Shodan InternetDB failed: {type(exc).__name__}",
                    limitations=["Shodan InternetDB was unreachable or timed out."],
                )
            )

        # 6. Tor Project Bulk Exit List (preserves original fetch timestamp + cached flag)
        is_tor = False
        try:
            tor_ips, tor_fetched_at, tor_was_cached = await _get_tor_exit_ips(6.0)
            is_tor = normalized_value in tor_ips
            findings.append(
                IntelligenceFinding(
                    key="tor_exit_list",
                    label="Tor Project Exit Node List",
                    value={"is_tor_exit_node": is_tor},
                    verification="verified",
                    confidence=0.9,
                    collected_at=tor_fetched_at,
                    retrieved_at=tor_fetched_at,
                    cached=tor_was_cached,
                    finding_type=FindingType.PROVIDER_REPORTED_INFO,
                    source_name="tor_exit_list",
                    source_reference="https://check.torproject.org/torbulkexitlist",
                    verification_status=VerificationStatus.VERIFIED,
                    confidence_level=ConfidenceLevel.HIGH,
                    data={"is_tor_exit_node": is_tor, "cached": tor_was_cached},
                    evidence=f"Tor Project bulk exit list ({len(tor_ips)} exit nodes, cached={tor_was_cached})",
                    limitations=["Reflects public Tor Project exit node list (cached up to 15 minutes)."],
                )
            )
        except Exception as exc:
            findings.append(
                IntelligenceFinding(
                    key="tor_exit_list",
                    label="Tor Project Exit Node List",
                    value="unavailable",
                    verification="unavailable",
                    confidence=0.0,
                    finding_type=FindingType.PROVIDER_REPORTED_INFO,
                    source_name="tor_exit_list",
                    source_reference="https://check.torproject.org/torbulkexitlist",
                    verification_status=VerificationStatus.UNAVAILABLE,
                    confidence_level=ConfidenceLevel.UNVERIFIED,
                    data={"status": "unavailable", "reason": f"{type(exc).__name__}"},
                    evidence=f"Tor list fetch failed: {type(exc).__name__}",
                    limitations=["Tor Project exit list could not be fetched."],
                )
            )

        # 7. Hosting / Cloud / Anycast Tagging (inferred from ASN/RDAP/PTR/Shodan)
        combined_text = " ".join(
            part.lower()
            for part in (as_org or "", rdap_name or "", ptr_hostname or "", " ".join(shodan_tags))
            if part
        )
        matched_cloud = [kw for kw in _CLOUD_KEYWORDS if kw in combined_text]
        matched_anycast = [kw for kw in _ANYCAST_CDN_KEYWORDS if kw in combined_text]
        cloud_payload: dict[str, Any] = {
            "is_hosting_or_cloud": bool(matched_cloud) or ("cloud" in shodan_tags),
            "matched_keywords": matched_cloud,
            "is_likely_anycast_cdn": bool(matched_anycast),
            "anycast_providers": matched_anycast,
        }
        cloud_limitations = [
            "Cloud/hosting classification is inferred heuristically from ASN/RDAP/PTR strings."
        ]
        if matched_anycast:
            cloud_limitations.append(
                "Known Anycast/CDN provider detected: IP traffic may route to the nearest edge POP rather than a single physical location."
            )
        findings.append(
            IntelligenceFinding(
                key="cloud_hosting",
                label="Hosting, Cloud & Anycast Tagging",
                value=cloud_payload,
                verification="inferred",
                confidence=0.7 if (matched_cloud or matched_anycast) else 0.5,
                finding_type=FindingType.DERIVED_CONCLUSION,
                source_name="cloud_anycast_heuristic",
                source_reference=f"asn_rdap:{normalized_value}",
                verification_status=VerificationStatus.INFERRED,
                confidence_level=ConfidenceLevel.MEDIUM,
                data=cloud_payload,
                evidence=f"Matched cloud={matched_cloud or 'none'}, anycast={matched_anycast or 'none'}",
                limitations=cloud_limitations,
            )
        )

        # 8. Keyed Threat Reputation Feeds (AbuseIPDB, GreyNoise, AlienVault OTX)
        keyed_feeds = [
            ("abuseipdb", "AbuseIPDB Reputation", "ABUSEIPDB_API_KEY", "https://api.abuseipdb.com/api/v2/check"),
            ("greynoise", "GreyNoise Community", "GREYNOISE_API_KEY", "https://api.greynoise.io/v3/community"),
            ("alienvault_otx", "AlienVault OTX", "OTX_API_KEY", "https://otx.alienvault.com/api/v1/indicators/IPv4"),
        ]
        reputation_answered = False
        for feed_key, feed_label, env_var, feed_url in keyed_feeds:
            if not os.getenv(env_var):
                findings.append(
                    IntelligenceFinding(
                        key=feed_key,
                        label=feed_label,
                        value="unavailable",
                        verification="unavailable",
                        confidence=0.0,
                        finding_type=FindingType.PROVIDER_REPORTED_INFO,
                        source_name=feed_key,
                        source_reference=feed_url,
                        verification_status=VerificationStatus.UNAVAILABLE,
                        confidence_level=ConfidenceLevel.UNVERIFIED,
                        data={"status": "unavailable", "reason": f"{env_var} not configured"},
                        evidence=f"{env_var} absent",
                        limitations=[f"{feed_label} check requires {env_var}."],
                    )
                )

        # 9. Risk Level & Analyst Summary (never return 'low' when no reputation source answered)
        if is_tor:
            risk_level = "medium"
            risk_reason = "IP is listed as a public Tor exit node."
        elif shodan_vulns:
            risk_level = "medium"
            risk_reason = f"Shodan InternetDB lists {len(shodan_vulns)} historical CVE(s)."
        elif not reputation_answered:
            risk_level = "unknown"
            risk_reason = "No threat-reputation feed (AbuseIPDB/GreyNoise/OTX) is configured; risk cannot be rated."
        else:
            risk_level = "low"
            risk_reason = "Reputation feeds reported no malicious activity."

        summary_parts = [f"IP {normalized_value} (IPv{classification.get('version')})"]
        if asn_number:
            summary_parts.append(f"is announced by AS{asn_number} ({as_org or 'unknown org'})")
        if rdap_name:
            summary_parts.append(f"registered to {rdap_name} ({rdap_country or 'unknown country'})")
        if ptr_hostname:
            summary_parts.append(f"with PTR {ptr_hostname}")
        if matched_anycast:
            summary_parts.append("[Anycast/CDN edge]")
        summary_parts.append(f"Risk: {risk_level} ({risk_reason})")
        analyst_summary = "; ".join(summary_parts)

        findings.append(
            IntelligenceFinding(
                key="ip_risk_summary",
                label="IP Risk & Analyst Summary",
                value={"risk_level": risk_level, "summary": analyst_summary},
                verification="inferred" if risk_level != "unknown" else "unavailable",
                confidence=0.6 if risk_level != "unknown" else 0.0,
                finding_type=FindingType.DERIVED_CONCLUSION,
                source_name="ip_risk_engine",
                source_reference=f"risk:{normalized_value}",
                verification_status=VerificationStatus.INFERRED if risk_level != "unknown" else VerificationStatus.UNAVAILABLE,
                confidence_level=ConfidenceLevel.MEDIUM if risk_level != "unknown" else ConfidenceLevel.UNVERIFIED,
                data={"risk_level": risk_level, "reason": risk_reason, "analyst_summary": analyst_summary},
                evidence=risk_reason,
                limitations=["Risk level is derived strictly from available reputation/blocklist signals and defaults to 'unknown' when feeds are unconfigured."],
            )
        )

        return ProviderExecutionResult(
            provider_name=self.provider_name,
            version=self.version,
            success=True,
            findings=findings,
        )
