# VYUHA TRACE — Troubleshooting

- **Docker daemon not reachable (`pipe/dockerDesktopLinuxEngine`)**: Start Docker Desktop and wait for the Linux engine to report Ready.
- **Ollama unavailable**: AI endpoints (`/api/v1/ai/status`, `/api/v1/ai/analyze`, `/api/v1/ai/report`) automatically fall back to deterministic evidence-grounded analysis without affecting Identity, Location, or OSINT services.
- **GeoIP coordinates missing**: Download MaxMind GeoLite2-City `.mmdb` and set `GEOIP_DB_PATH` in `.env`. Private/loopback IPs are intentionally excluded from external GeoIP lookups.
- **429 Rate Limit Exceeded**: Wait for the `Retry-After` interval or adjust `RATE_LIMIT_*` in `.env` for local development.
