# VYUHA TRACE — Data Sources, Providers, Terms & Live Verification

This document records every intelligence source, library, protocol, rate limit, cost, licence/attribution, freshness model, `verified`/`inferred`/`unavailable` classification, limitation, and live connectivity test result for VYUHA TRACE.

---

## 1. OSINT Providers & Endpoints

| Provider / Source | Purpose | Endpoint / Library | Auth | Rate Limit & Cost | Licence / Attribution | Freshness | Classification | Known Limitations | Last Live Test |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **libphonenumber (`phonenumbers`)** | E.164 normalization, country/region, line type, original carrier prefix | Local Python library (`phonenumbers==8.13.52`) | None (local) | Unlimited, Free | Apache-2.0 (Google libphonenumber) | Static library metadata | `verified` (numbering plan), `inferred` (carrier) | Carrier is original prefix allocation only; **number portability** may make it wrong. Cannot reveal subscriber, tower, or GPS. | 2026-12-03 |
| **IMEI / IMEISV Analyzer** | 15-digit Luhn checksum, 16-digit IMEISV SVN, 8-digit TAC extraction | Local Python validator (`analyze_imei`) | None (local) | Unlimited, Free | Internal VYUHA TRACE | Deterministic | `verified` | Format/Luhn only; does not verify physical handset authenticity or query carrier EIR. | 2026-12-03 |
| **GSMA TAC Database** | Map 8-digit TAC to hardware brand/model | Local TAC DB (optional, not bundled) | N/A | N/A | Requires licensed GSMA TAC feed | N/A | `unavailable` | Not configured; explicitly returns `verification: "unavailable"`. | 2026-12-03 |
| **RDAP (`rdap.org` + RIRs)** | Authoritative IP block & domain registration metadata | `https://rdap.org/ip/<ip>` (redirects to `rdap.arin.net`, `rdap.ripe.net`, `rdap.apnic.net`, `rdap.lacnic.net`, `rdap.afrinic.net`) | None | Fair-use per RIR, Free | ICANN / RIR public RDAP | Real-time registry | `verified` | Reflects ISP/ASN allocation, not individual subscriber or street address. | 2026-12-03 |
| **RIPEstat Data API** | Keyless BGP ASN, AS holder/org, announced prefix fallback | `https://stat.ripe.net/data/network-info/data.json`, `as-overview` | None (<1,000 req/day; registration requested above 1,000/day) | Max 8 concurrent req/IP, Free | RIPE NCC (RIPEstat Service Terms & Conditions) | Near real-time (RIPE RIS) | `inferred` | Reflects BGP routing/ISP holder, not end-user identity. | 2026-12-03 |
| **DNS Resolver (`dnspython`)** | Email MX/SPF/DMARC, Domain A/AAAA/MX/NS/TXT, IP Reverse DNS (PTR) | `dnspython==2.7.0` public DNS | None | Local resolver / upstream DNS limits, Free | ISC Licence | Live DNS TTL | `verified` | Public DNS records only. PTR is operator-controlled. | 2026-12-03 |
| **Shodan InternetDB** | Cached open ports, tags, CPEs, CVEs, historical hostnames | `https://internetdb.shodan.io/<ip>` | None | Fair-use public endpoint, Free | Shodan InternetDB | Cached periodic scans | `inferred` | Cached, not live scans. Hostnames are **historical, not authoritative**. | 2026-12-03 |
| **Tor Project Bulk Exit List** | Identify public Tor exit nodes | `https://check.torproject.org/torbulkexitlist` | None | Cached 15 min in-process (`cached: true`), Free | The Tor Project | 15-minute cache (`retrieved_at` preserves original fetch time) | `verified` | Public exit nodes only; does not cover bridges or relays. | 2026-12-03 |
| **Certificate Transparency (`crt.sh`)** | Subdomain & TLS certificate history | `https://crt.sh/` | None | Public rate-limited (can time out under load), Free | Sectigo / crt.sh | Near real-time CT logs | `verified` | Historical CT entries; subject to upstream timeouts. | 2026-12-03 |
| **MaxMind GeoLite2** | Approximate IP city/region + accuracy radius | Local `.mmdb` (`GEOIP_DB_PATH`) | Optional local file | Local, Free (GeoLite2 EULA) | MaxMind GeoLite2 | Periodic DB updates | `inferred` (`unavailable` if unconfigured) | Coarse ISP/city approximation only; never street-level GPS. | 2026-12-03 |
| **AbuseIPDB / GreyNoise / AlienVault OTX** | IP threat reputation & abuse scoring | Keyed REST APIs (`ABUSEIPDB_API_KEY`, `GREYNOISE_API_KEY`, `OTX_API_KEY`) | API key required | Vendor tier limits | Respective vendor terms | Vendor-dependent | `unavailable` (when key unset) | Risk engine returns `unknown` (never `low`) when all reputation feeds are `unavailable`. | 2026-12-03 |
| **Have I Been Pwned (v3)** | Email public breach exposure | `https://haveibeenpwned.com/api/v3` (`HIBP_API_KEY`) | Paid API key | Vendor tier limits, Paid | Have I Been Pwned (CC BY 4.0) | Vendor-dependent | `unavailable` (when key unset) | Never guesses breach status without a valid key. | 2026-12-03 |
| **Mailbox Existence** | SMTP VRFY / RCPT TO probing | Disabled | N/A | N/A | N/A | N/A | `unavailable` | Intentionally disabled; unreliable and blocked by major providers. | 2026-12-03 |

---

## 2. Live Connectivity & Verification Test Results (2026-12-03)

Executed directly against the running Docker backend (`http://127.0.0.1:8000/api/v1`) and cross-checked with Windows `Resolve-DnsName`:

| Investigation / Check | Input | Observed Result | Latency / Status |
| :--- | :--- | :--- | :--- |
| **Health (`GET /osint/sources/health`)** | All 13 sources | `overall_status: "degraded (1 down, 5 unconfigured)"` (crt.sh timed out at 5.1s; 5 keyed/DB sources unconfigured; 7 sources `up`) | `200 OK` |
| **Mobile (`POST /osint/mobile`)** | `6363907325` (`IN`) | `+916363907325`, `phone_numbering_plan: verified (0.95)`, `phone_carrier: "Reliance Jio" (inferred, 0.45)` | `200 OK` |
| **Mobile invalid (`POST /osint/mobile`)** | `12345` (`IN`) | `is_valid: false`, `phone_numbering_plan: unavailable`, `phone_carrier: unavailable` | `200 OK` |
| **IP Anycast (`POST /osint/ip`)** | `1.1.1.1` | `AS13335` (`CLOUDFLARENET`), RDAP `APNIC-LABS` (`AU`), Shodan ports `[53,80,443,...]` (`inferred`), Tor `false` (`verified`), cloud/anycast tagged, `risk_level: "unknown"` | `200 OK` |
| **IP Anycast (`POST /osint/ip`)** | `8.8.8.8` | `AS15169` (`GOOGLE - Google LLC`), RDAP `GOGL`, PTR `dns.google`, Shodan `[53,443]` (`inferred`), Tor `false` (`cached: true`, original `retrieved_at`), `risk_level: "unknown"` | `200 OK` |
| **IP Hosting (`POST /osint/ip`)** | `140.82.121.4` | `AS36459` (`GITHUB - GitHub, Inc.`), RDAP `GITHU`, Shodan `[22,80,443]` (`inferred`), Tor `false` (`cached: true`), `risk_level: "unknown"` | `200 OK` |
| **IP Private (`POST /osint/ip`)** | `192.168.1.1` | Rejected as non-public (`VALIDATION_ERROR`) | `422` |
| **IMEI Valid (`POST /osint/imei`)** | `863494076977819` | `format_type: "IMEI_15"`, `luhn_valid: true` (`verified`), `tac: "86349407"`, `imei_tac_db: unavailable` | `200 OK` |
| **IMEI Invalid (`POST /osint/imei`)** | `863494076977818` | `format_type: "IMEI_15"`, `luhn_valid: false` (`unavailable`), `tac: "86349407"` | `200 OK` |
| **IMEISV 16-digit (`POST /osint/imei`)** | `8634940769778101` | `format_type: "IMEISV_16"`, `luhn_applicable: false`, `svn: "01"` (`verified`), `imei_tac_db: unavailable` | `200 OK` |
| **Email + DNS Cross-Check (`POST /osint/email`)** | `security@google.com` | MX `10 smtp.google.com`, SPF `v=spf1 include:_spf.google.com ~all`, DMARC `v=DMARC1; p=reject; rua=mailto:mailauth-reports@google.com` — **exact match** with `Resolve-DnsName`; HIBP & mailbox = `unavailable` | `200 OK` |

---

## 3. Consent-Based People Location Intelligence

- **Exact GPS**: Collected only from the sharer's own device after explicit `LocationConsent` and active `LocationSharingPreference`. Never derived from IP, phone, email, or IMEI.
- **Invitations**: Single-use tokens, stored as SHA-256 `token_hash` (never plaintext), expire automatically, and **accepting an invitation does NOT start location sharing** (consent + sharing control are separate steps).
- **WebSocket (`WS /api/v1/location/stream`)**: Authenticates via `Authorization: Bearer <jwt>` header or first-message JSON handshake `{"token": "<jwt>"}` (never in URL query strings), expires SQLAlchemy identity map every 2s, emits `sharing_ended` when a contact pauses/stops/revokes, and closes with `4401` on invalid/expired JWT.
- **Freshness**: Derived from `captured_at` (`device_time`) age — `live`, `stale`, `last_known`, `paused`, `stopped`. Non-member REST history queries return `404`.
