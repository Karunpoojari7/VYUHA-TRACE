# PHASE 4 ARCHITECTURE ASSESSMENT — Unified Investigation Engine

## 1. Existing Capabilities Inspected
- **`backend/app/api/investigate.py`**:
  - `POST /api/v1/investigate`, `GET /api/v1/investigate`, `GET /api/v1/investigate/{id}`, `POST /api/v1/investigate/{id}/cancel`.
  - Enforces owner-only access, idempotency key deduplication, and phone/IMEI location boundaries.
- **`backend/app/core/findings.py`**:
  - Standard `IntelligenceFinding` schema with `finding_id`, `finding_type`, `source_name`, `source_reference`, `observed_at`, `collected_at`, `verification_status`, `confidence_level`, `data`, `limitations`.
- **`backend/app/workers/celery_app.py`**:
  - Redis-backed Celery worker (`vyuha-celery-worker`) running in Docker Compose.
- **`frontend/src/components/intelligence/UniversalSearch.tsx`** & **`InvestigationResultsPage.tsx`**:
  - Auto-detects identifier type, submits `POST /api/v1/investigate`, and renders Overview, AI Panel, Location, Relationships, Evidence Explorer, and Timeline.

## 2. Identified Orchestration Gaps
1. **Per-Service Status & Granular States**: `InvestigateResponse` lacks `service_statuses` and `partially_completed` / `queued` / `failed` state transitions.
2. **Async Celery Investigation Execution**: `POST /api/v1/investigate` only runs synchronously; it does not dispatch a Celery background investigation task when `execute_sync=false`.
3. **Finding Provenance Extensions**: `IntelligenceFinding` lacks `service_origin`, `investigation_id`, and `supporting_finding_ids`.
4. **Deterministic Evidence Correlation Engine**: Cross-service derived correlations (e.g., Domain+DNS+CT, Email+Domain+MX, IP+RDAP+GeoIP) are not yet emitted as explicit `derived_conclusion` findings with `supporting_finding_ids`.
5. **Frontend Progress & Service Selection**: `UniversalSearch.tsx` does not let users review/toggle individual services or choose async execution, and `InvestigationResultsPage.tsx` does not poll in-progress investigations or display per-service status cards.
