# VYUHA TRACE — Architecture

VYUHA TRACE is a **modular monolith** backend built with Python and FastAPI, designed for local-first, self-hosted OSINT and authorized location intelligence.

## Core Services (Strictly 4)

1. **Identity Service** (`backend/app/services/identity/`)
   - Validates and extracts public metadata for phone numbers (`phonenumbers`), email addresses (`email-validator` + `dnspython`), public usernames, IPv4/IPv6 addresses, and IMEI numbers (15-digit + Luhn + TAC).
2. **Location Service** (`backend/app/services/location/`)
   - Manages device registration, versioned revocable consents, sharing sessions, authorized GPS ingestion (`GEOGRAPHY(POINT, 4326)`), approximate IP geolocation, public geotagged evidence, and retention purges.
3. **OSINT Service** (`backend/app/services/osint/`)
   - Executes modular provider adapters (DNS, Domain RDAP/CT, Username, Email, IP) via an SSRF/DNS-rebinding-resistant HTTP client (`safe_http_get`) and Celery/Redis job orchestration.
4. **AI Service** (`backend/app/services/ai/`)
   - Integrates optionally with local Ollama for evidence-grounded correlation, confidence capping, prompt-injection defense, and structured report generation.

## Shared Infrastructure

- **FastAPI** (`AsyncSession` via `asyncpg`) for non-blocking HTTP APIs.
- **Celery** (`Session` via `psycopg`) with an independent synchronous pool for background jobs.
- **PostgreSQL 16 + PostGIS 3.4** and **Redis 7.4** on an internal-only Docker network (`internal_net`).
- **Unified Pipeline** (`POST /api/v1/investigate`) coordinating applicable services while enforcing technical and legal boundaries.
