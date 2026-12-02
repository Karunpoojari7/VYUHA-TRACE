# FRONTEND API INTEGRATION MATRIX — VYUHA TRACE V1.0

Base URL: `http://localhost:8000/api/v1` (proxied via Vite `/api/v1` in local dev).

## Existing Endpoints Used Directly
- **Auth**: `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`, `GET /auth/sessions`, `DELETE /auth/sessions/{session_id}`
- **Health**: `GET /health`
- **Identity**: `POST /identity/phone`, `POST /identity/email`, `POST /identity/username`, `POST /identity/ip`, `POST /identity/imei`
- **Location**: `POST /location/devices`, `POST /location/consent`, `DELETE /location/consent/{consent_id}`, `POST /location/sessions`, `POST /location/sessions/{session_id}/stop`, `POST /location/gps`, `POST /location/ip`, `POST /location/evidence`, `GET /location/me/latest`, `GET /location/me/history`
- **OSINT**: `POST /osint/jobs`, `GET /osint/jobs/{job_id}`, `POST /osint/jobs/{job_id}/cancel`
- **AI**: `GET /ai/status`, `POST /ai/analyze`, `POST /ai/report`
- **Unified**: `POST /investigate`, `GET /investigate/{investigation_id}`, `POST /investigate/{investigation_id}/cancel`

## Smallest Missing Endpoints Added in Milestone 1
To support real user-owned history and management views without fake data:
1. `GET /api/v1/investigate` — List investigations owned by `current_user.id`.
2. `GET /api/v1/location/devices` — List devices owned by `current_user.id`.
3. `GET /api/v1/location/consent` — List consents owned by `current_user.id`.
4. `GET /api/v1/location/sessions` — List location sharing sessions owned by `current_user.id`.
5. `GET /api/v1/osint/jobs` — List OSINT jobs owned by `current_user.id`.
6. `GET /api/v1/ai/reports` — List AI reports owned by `current_user.id`.
7. Update `ALLOWED_ORIGINS` default in `backend/app/core/config.py` and `.env.example` to include `http://localhost:5173` and `http://127.0.0.1:5173`.
