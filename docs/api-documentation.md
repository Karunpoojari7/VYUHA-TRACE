# VYUHA TRACE — API Documentation

Interactive OpenAPI / Swagger UI is served at `http://localhost:8000/docs` (ReDoc at `http://localhost:8000/redoc`).

## Health
- `GET /health` — Service liveness and version.

## Authentication (`/api/v1/auth`)
- `POST /api/v1/auth/register` — Register a `PUBLIC_USER` account.
- `POST /api/v1/auth/login` — Issue JWT access token + rotating refresh token.
- `POST /api/v1/auth/refresh` — Rotate refresh token (revokes family on reuse).
- `POST /api/v1/auth/logout` — Revoke current session.
- `GET /api/v1/auth/me` — Current user profile.
- `GET /api/v1/auth/sessions` / `DELETE /api/v1/auth/sessions/{session_id}` — Session management.

## Identity Service (`/api/v1/identity`)
- `POST /api/v1/identity/phone`
- `POST /api/v1/identity/email`
- `POST /api/v1/identity/username`
- `POST /api/v1/identity/ip`
- `POST /api/v1/identity/imei`

## Location Service (`/api/v1/location`)
- `POST /api/v1/location/devices`
- `POST /api/v1/location/consent` / `DELETE /api/v1/location/consent/{consent_id}`
- `POST /api/v1/location/sessions` / `POST /api/v1/location/sessions/{session_id}/stop`
- `POST /api/v1/location/gps`
- `POST /api/v1/location/ip`
- `POST /api/v1/location/evidence`
- `GET /api/v1/location/me/latest` / `GET /api/v1/location/me/history`

## OSINT Service (`/api/v1/osint`)
- `POST /api/v1/osint/jobs`
- `GET /api/v1/osint/jobs/{job_id}`
- `POST /api/v1/osint/jobs/{job_id}/cancel`

## AI Service (`/api/v1/ai`)
- `GET /api/v1/ai/status`
- `POST /api/v1/ai/analyze`
- `POST /api/v1/ai/report`

## Unified Pipeline (`/api/v1/investigate`)
- `POST /api/v1/investigate`
- `GET /api/v1/investigate/{investigation_id}`
- `POST /api/v1/investigate/{investigation_id}/cancel`
