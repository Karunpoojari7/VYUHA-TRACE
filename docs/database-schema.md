# VYUHA TRACE — Database Schema

Managed with **Alembic** (`backend/migrations/`).

## Tables

| Table | Purpose | Key Security / Geospatial Features |
|---|---|---|
| `roles` | RBAC roles (`PUBLIC_USER`, `INVESTIGATOR`, `ADMIN`) | Unique role name |
| `users` | User accounts | Argon2id `password_hash`, `status`, MFA-ready columns |
| `user_sessions` | Refresh token families | SHA-256 `refresh_token_hash`, `family_id` reuse detection, `revoked_at` |
| `identifiers` | Investigated digital identifiers | Fernet `encrypted_value` + `HMAC-SHA256` fingerprint |
| `devices` | Registered user devices | `device_fingerprint_hmac`, owner FK |
| `consents` | Explicit location sharing consents | `consent_version`, `expires_at`, `revoked_at` |
| `location_sessions` | Active GPS sharing sessions | Bound to `device_id` + `consent_id` |
| `location_events` | Geospatial events | PostGIS `GEOGRAPHY(POINT, 4326)`, `retention_expires_at` |
| `osint_jobs` | Background/sync OSINT jobs | `idempotency_key`, encrypted input, `provider_errors`, `cancelled` |
| `intelligence_results` | Standardized findings | Provenance, `verification_status`, `confidence_level` |
| `ai_reports` | Generated intelligence reports | Structured `report_json`, `confidence_level` |
| `investigations` | Unified pipeline records | `idempotency_key`, `result_json`, owner FK |
| `audit_logs` | Append-only audit trail | No passwords, tokens, raw identifiers, or exact GPS |
