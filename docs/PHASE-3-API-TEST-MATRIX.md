# PHASE 3 API TEST MATRIX

| Flow / Test Case | Endpoint(s) | Expected Behavior | Verification Method |
|---|---|---|---|
| Identity: Phone, Email, Username, IP, IMEI | `POST /api/v1/identity/{phone,email,username,ip,imei}` | Validated metadata + `IntelligenceFinding[]` + explicit limitations | Backend `pytest` + Live Docker API test |
| Location: Device -> Consent -> Session -> GPS -> Latest -> History -> Stop -> Revoke | `/api/v1/location/*` | GPS accepted only while consent & session active; `403` after revoke | Backend `pytest` + Live Docker PostGIS test |
| Location: IP Geolocation | `POST /api/v1/location/ip` | Public IP returns approximate/unconfigured; private IP returns `422` | Backend `pytest` + Live Docker API test |
| Location: Public Evidence | `POST /api/v1/location/evidence` | Persisted as `public_evidence` (`unverified`) | Live Docker API test |
| OSINT: Sync & Async Celery Job + Cancel | `POST/GET /api/v1/osint/jobs`, `/cancel` | Celery worker executes via Redis + Postgres; partial failures isolated | Backend `pytest` + Live Docker Celery/Redis test |
| AI: Status, Analyze, Report, List | `GET /ai/status`, `POST /ai/{analyze,report}`, `GET /ai/reports` | Graceful fallback when Ollama offline; confidence capped; claims cited | Backend `pytest` + Live Docker API test |
| Cross-Service Unified Pipeline | `POST /api/v1/investigate` | Identity-only, OSINT-only, multi-service, idempotency, cancellation | Backend `pytest` + Live Docker API test |
| Two-User Isolation & Auth | All user-owned `GET`/`POST`/`DELETE` | User B cannot read/modify User A's jobs, investigations, or GPS | Backend `pytest` + Live Docker API test |
