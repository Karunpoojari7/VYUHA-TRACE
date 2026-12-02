# VYUHA TRACE — OSINT Integrations

All OSINT providers implement `BaseOSINTProvider` (`backend/app/services/osint/providers/base.py`) with strict input validation, per-provider timeouts, failure isolation, and `IntelligenceFinding` normalization.

| Provider | Query Types | Data Source |
|---|---|---|
| `dnspython_resolver` | `domain` | Direct DNS queries (`A`, `AAAA`, `MX`, `NS`, `TXT`, `CNAME`, `SOA`, `SPF`, `DMARC`) |
| `rdap_and_ct_domain` | `domain` | Public RDAP (`rdap.org`) and Certificate Transparency (`crt.sh`) via `safe_http_get` |
| `controlled_username_osint` | `username` | Allowlisted public platforms (`github`, `gitlab`, `reddit`, `dev.to`) via `safe_http_get` |
| `email_domain_osint` | `email` | Syntax validation + public domain MX/SPF/DMARC inspection |
| `ip_rdap_geoip` | `ip` | IPv4/IPv6 classification + optional local MaxMind GeoLite2 + `rdap.org/ip` |
