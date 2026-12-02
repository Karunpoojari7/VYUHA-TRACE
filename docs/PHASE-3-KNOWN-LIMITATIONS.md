# PHASE 3 KNOWN LIMITATIONS

1. **Optional External Providers**:
   - **Ollama**: When Ollama is not running on the host (`host.docker.internal:11434`), AI endpoints operate in deterministic fallback mode (`ollama_used: false`).
   - **MaxMind GeoLite2**: No `.mmdb` file is bundled; IP geolocation returns approximate network/RDAP metadata without coordinates unless `GEOIP_DB_PATH` is configured.
2. **External OSINT Live Network Calls**:
   - Automated unit/integration tests mock `rdap.org`, `crt.sh`, and username platform HTTP responses (`respx`) for deterministic offline CI; live external queries depend on outbound internet connectivity and third-party rate limits.
3. **Headless Browser UI Click-Through**:
   - `chrome_devtools` MCP was unable to attach because Chrome remote debugging was not active on the host; UI behavior was verified via Vitest + React Testing Library (`7/7`) and live HTTP integration against the Dockerized backend.
4. **Pending Future Phases**:
   - Leaflet interactive map visualization (Location Visualization phase) and native Android Kotlin/Jetpack Compose app (Android phase) are not part of Phase 3.
