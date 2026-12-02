# PRODUCT IMPLEMENTATION ROADMAP

Development follows a strict sequential 7-phase order. No phase begins until the previous phase is verified and documented in `PHASE-N-VERIFICATION.md`.

## Phase 1 — Web Application (React + TypeScript + Vite + Tailwind CSS)
- Scaffold `frontend/` with Vite, React 18+, TypeScript (strict), Tailwind CSS, React Router, and Axios/Fetch API client with automatic JWT refresh-token rotation.
- Implement minimal, smallest-change backend list endpoints (`GET /api/v1/investigate`, `GET /api/v1/location/devices`, `GET /api/v1/location/consent`, `GET /api/v1/location/sessions`, `GET /api/v1/osint/jobs`, `GET /api/v1/ai/reports`).
- Build all 11 required pages with clean light-theme UI, responsive layout, accessible forms, and real backend integration:
  1. Landing / Welcome Page (`/`)
  2. Registration Page (`/register`)
  3. Login Page (`/login`)
  4. Main Home Page (`/home`)
  5. Identity Intelligence Page (`/identity`)
  6. Location Intelligence Page (`/location`)
  7. OSINT Intelligence Page (`/osint`)
  8. AI Intelligence Page (`/ai`)
  9. Investigation Results Page (`/investigations/:id`)
  10. Investigation History Page (`/history`)
  11. Account and Privacy Settings (`/settings`)

## Phase 2 — Intelligence Results Experience
- Build unified findings cards displaying `finding_type`, `source_name`, `source_reference`, `observed_at`, `collected_at`, `verification_status`, `confidence_level`, `data`, and `limitations`.
- Add expandable evidence details, contradiction indicators, chronological investigation timeline, and client-side JSON/Markdown/Printable report export.
- Visually distinguish verified facts, unverified observations, and AI-generated interpretations.

## Phase 3 — Location Visualization
- Integrate Leaflet / OpenStreetMap (`react-leaflet`) with explicit accuracy circles for authorized GPS (`accuracy_meters`) and approximate IP geolocation (`uncertainty_radius_km` + mandatory accuracy warning banner).
- Display authorized sharing sessions, location history (owner-only), and one-click session stop / consent revocation controls.

## Phase 4 — Android Application (Kotlin + Jetpack Compose)
- Scaffold `android/` native Kotlin + Jetpack Compose project after web APIs are stable.
- Implement EncryptedSharedPreferences token storage, Retrofit/OkHttp HTTPS client with refresh-token interceptor, registration/login, explicit Android foreground/background location permissions, clear consent explanation, start/stop sharing session, sync status, location history, consent revocation, and logout.

## Phase 5 — Advanced AI Intelligence
- Add `POST /api/v1/ai/ask` backend endpoint for evidence-grounded Q&A with prompt-injection defense.
- Wire multi-source correlation, contradiction detection, uncertainty explanations, and interactive evidence Q&A into the Web AI Intelligence & Results pages.

## Phase 6 — Security and Privacy Audit
- Conduct end-to-end security review across Web, Android, and Backend (JWT/refresh handling, XSS/CSRF/CSP, SSRF, rate limiting, RBAC, consent enforcement, log redaction, dependency audit).
- Produce formal Security Assessment Report with findings, severity, and remediation.

## Phase 7 — Deployment and Release
- Add `frontend` service (Nginx/static build with `/api` reverse proxy and security headers) to `infrastructure/docker-compose.yml`.
- Finalize deployment, backup/restore, monitoring/health checks, API integration docs, release notes, and `FINAL-PRODUCT-VERIFICATION.md`.
