# VYUHA TRACE

**Local-First, Self-Hosted OSINT & Location Intelligence Backend**

VYUHA TRACE is a modular monolith backend built with FastAPI, PostgreSQL/PostGIS, Redis, Celery, and optional local Ollama AI inference.

## Core Services

1. **Identity Service** — Phone, email, username, IP, and IMEI validation & public metadata analysis.
2. **Location Service** — Consent-based authorized GPS ingestion, approximate IP geolocation, and public geospatial evidence (PostGIS `GEOGRAPHY(POINT, 4326)`).
3. **OSINT Service** — Modular provider adapters for DNS, Domain (RDAP & Certificate Transparency), Username, Email, and IP intelligence with Celery job orchestration and SSRF/DNS-rebinding defenses.
4. **AI Service** — Optional local Ollama integration for structured intelligence correlation, confidence assessment, and report generation with prompt-injection defenses.

## Legal & Ethical Boundary

- Phone numbers, email addresses, usernames, and IMEI numbers **cannot** independently reveal someone's exact GPS location.
- Exact location data requires explicit, revocable user consent and authenticated device registration.
- No stealth tracking, credential harvesting, or unauthorized access is permitted.

## Quick Start

See [docs/installation-guide.md](docs/installation-guide.md) and `scripts/setup.ps1`.
