# WEB APPLICATION ARCHITECTURE — VYUHA TRACE V1.0

## 1. Technology Stack
- **UI Framework**: React 18+ with TypeScript (`strict: true`)
- **Build Tool**: Vite 6
- **Styling**: Tailwind CSS (clean light-theme palette: white & `#F8FAFC` surfaces, `#0F172A` slate text, `#2563EB` / `#4F46E5` blue/indigo accents)
- **Routing**: `react-router-dom` v7
- **Server State & Async Polling**: `@tanstack/react-query` v5
- **HTTP Client**: `axios` with typed request/response interceptors and automatic 401 refresh-token rotation
- **Icons**: `lucide-react`

## 2. Security & Token Architecture
- **No Password Storage**: Passwords are never stored in browser storage.
- **Token Handling**:
  - `access_token` (15-min JWT) is kept in React memory only (never `localStorage`).
  - `refresh_token` (7-day opaque token) is kept in memory / `sessionStorage` for tab-scoped continuity without long-lived `localStorage` persistence; logout immediately revokes the backend session and clears client state.
- **XSS & Link Safety**: All untrusted OSINT findings, DNS TXT records, RDAP strings, and AI text are rendered as escaped React text (never `dangerouslySetInnerHTML`). External URLs are validated to `http://` or `https://` only.
- **No Frontend Secrets**: Only `VITE_API_BASE_URL` (default `http://localhost:8000/api/v1`, or `/api/v1` via Vite dev proxy) is used.

## 3. Application Structure (`frontend/`)
```text
frontend/
  index.html
  package.json
  tsconfig.json
  vite.config.ts
  tailwind.config.js
  postcss.config.js
  src/
    main.tsx
    index.css
    App.tsx
    api/
      client.ts          # Axios instance + single-flight refresh-token rotation
      types.ts           # Exact TypeScript types matching backend Pydantic v2 schemas
      auth.ts
      identity.ts
      location.ts
      osint.ts
      ai.ts
      investigate.ts
    context/
      AuthContext.tsx
    utils/
      validators.ts      # Client-side input classification & validation
      exportReport.ts    # Client-side JSON / Markdown report export
    components/
      layout/
        AppShell.tsx
        ProtectedRoute.tsx
      common/
        Badge.tsx
        EmptyState.tsx
        ErrorAlert.tsx
        LoadingSpinner.tsx
      intelligence/
        UniversalSearch.tsx
        FindingCard.tsx
        TimelineView.tsx
    pages/
      LandingPage.tsx
      RegisterPage.tsx
      LoginPage.tsx
      HomePage.tsx
      IdentityPage.tsx
      LocationPage.tsx
      OsintPage.tsx
      AiPage.tsx
      InvestigationResultsPage.tsx
      InvestigationHistoryPage.tsx
      SettingsPage.tsx
```
