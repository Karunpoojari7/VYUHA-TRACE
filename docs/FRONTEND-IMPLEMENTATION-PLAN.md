# FRONTEND IMPLEMENTATION PLAN — VYUHA TRACE V1.0

## Milestone 1 — Minimal Backend List Endpoints & CORS
- Add owner-scoped `GET` list endpoints (`investigate`, `location/devices`, `location/consent`, `location/sessions`, `osint/jobs`, `ai/reports`).
- Include `http://localhost:5173` and `http://127.0.0.1:5173` in `ALLOWED_ORIGINS`.
- Add backend tests verifying list endpoints and cross-user isolation; confirm all backend tests pass.

## Milestone 2 — Frontend Scaffold & Typed API Layer
- Initialize `frontend/` with Vite, React, TypeScript, Tailwind CSS, React Router, TanStack Query, Axios, and Lucide Icons.
- Implement `src/api/client.ts` (Axios + single-flight JWT refresh-token rotation), `src/api/types.ts`, service API modules, `AuthContext`, and `ProtectedRoute`.

## Milestone 3 — Core Auth, Home, Universal Search & Settings Pages
- Build `LandingPage`, `RegisterPage`, `LoginPage`, `HomePage` (with `UniversalSearch`, 4 service shortcuts, recent investigation history, privacy notice), and `SettingsPage` (profile, active sessions, revocation, consent overview).

## Milestone 4 — Four Intelligence Services, Results & History Pages
- Build `IdentityPage` (phone, email, username, IP, IMEI tabs).
- Build `LocationPage` (devices, consents, sessions, GPS submission, IP geolocation with accuracy warning, public evidence, owner location history).
- Build `OsintPage` (job creation, sync/async execution, TanStack Query polling, cancellation).
- Build `AiPage` (Ollama status banner, findings analysis, report generation & saved reports).
- Build `InvestigationResultsPage` (expandable `FindingCard`, timeline, contradictions, AI separation, JSON/Markdown export) and `InvestigationHistoryPage`.

## Milestone 5 — Build, Live Integration Verification & Report
- Run `tsc --noEmit` and `npm run build`.
- Start live FastAPI backend (`uvicorn`) + Vite frontend (`vite`) and verify auth, all 4 services, unified search, async OSINT job polling, and responsive layout.
- Generate `WEB-APPLICATION-VERIFICATION.md`.
