# PHASE 4 IMPLEMENTATION PLAN

1. **Extend `IntelligenceFinding`** (`backend/app/core/findings.py`): Add optional `service_origin`, `investigation_id`, and `supporting_finding_ids` fields.
2. **Create Deterministic Correlation Engine** (`backend/app/core/correlation.py`): Correlate Domain+DNS+CT, Email+DNS, IP+RDAP/GeoIP, and Username findings into `derived_conclusion` findings with `supporting_finding_ids` and explicit non-attribution limitations.
3. **Create Unified Orchestrator & Celery Task** (`backend/app/services/investigate_engine.py` + `celery_app.py`):
   - Support states: `pending`, `queued`, `running`, `partially_completed`, `completed`, `failed`, `cancelled`.
   - Track `service_statuses` per service.
   - Support `execute_sync=true` (async FastAPI) and `execute_sync=false` (Celery sync DB worker).
   - Honest cancellation: mark `cancelled=True`; if already `completed`, report `"completed"` with `cancellation_note`.
4. **Upgrade Frontend** (`UniversalSearch.tsx`, `InvestigationResultsPage.tsx`, `types.ts`):
   - Service selection checkboxes, permission/consent notice, async toggle.
   - Real-time polling in `InvestigationResultsPage.tsx` when `pending`/`queued`/`running`, per-service status pills, and Cancel button.
5. **Testing & Verification**:
   - Backend unit + integration tests (`test_phase4_unified_engine.py`) covering single/multi-service, partial/complete failure, correlation provenance, idempotency, cancellation, user isolation, AI unavailable, and Celery execution.
   - Frontend Vitest tests (`phase4Unified.test.tsx`), `typecheck`, `vite build`.
   - Live Docker Compose verification (`postgres` PostGIS, `redis`, `celery-worker`, `backend`).
   - Update `docs/architecture.md`, `docs/api-documentation.md`, and write `PHASE-4-IMPLEMENTATION-REPORT.md`, `PHASE-4-VERIFICATION.md`, `PHASE-4-KNOWN-LIMITATIONS.md`.
