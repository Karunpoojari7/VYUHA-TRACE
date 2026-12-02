# PHASE 3 IMPLEMENTATION PLAN

## Step 2 — Close Integration Gaps Across the 4 Service Pages
1. **`IdentityPage.tsx`**: Add phone `default_region` selector, explicit `limitations` panel, and loading indicator.
2. **`LocationPage.tsx`**: Add Latest Authorized Location card (`GET /location/me/latest`), Public Location Evidence form (`POST /location/evidence`), `accuracy_meters` input, inline `Revoke Consent` button, and explicit GPS vs Approximate IP banner.
3. **`OsintPage.tsx`**: Render `provider_errors` clearly when a provider fails/times out, and add "Analyze Findings with AI" button navigating to `/ai` with findings state.
4. **`AiPage.tsx`**: Accept `findings` from router state, and render `supported_claims`, `rejected_claims`, `conflicts_detected`, `missing_evidence`, and `limitations`.

## Step 3 — Live Docker Infrastructure Verification (PostgreSQL/PostGIS, Redis, Celery, FastAPI)
1. Generate `.env` via `.\scripts\setup.ps1` (if not present).
2. Start Docker Compose stack (`postgres`, `redis`, `backend`, `celery-worker`).
3. Run `alembic upgrade head` inside the `backend` container against PostGIS.
4. Execute a live end-to-end verification script against `http://localhost:8000` testing:
   - Auth registration, login, refresh rotation, two-user isolation
   - Identity (all 5 endpoints)
   - Location (device, consent, session, GPS persisted in PostGIS `GEOGRAPHY(POINT, 4326)`, latest, history, public evidence, consent revocation blocking GPS)
   - OSINT (real Celery + Redis async job execution, polling until `completed`, plus idempotency)
   - AI (status, analyze, report generation & persistence)
   - Unified `/investigate` (phone boundary + multi-service)

## Step 4 — Automated Tests & Final Verification Reports
1. Add Vitest tests for the updated service pages (`src/test/phase3Services.test.tsx`).
2. Run `pytest -q`, `npm run typecheck`, `npm run test`, `npm run build`.
3. Write `PHASE-3-IMPLEMENTATION-REPORT.md`, `PHASE-3-VERIFICATION.md`, and `PHASE-3-KNOWN-LIMITATIONS.md`.
