# FRONTEND ARCHITECTURE

## 1. Technology Stack
- **Framework**: React 18+ with TypeScript (`strict: true`)
- **Build Tool**: Vite
- **Styling**: Tailwind CSS (clean light-theme design system, restrained motion, high-contrast typography)
- **Routing**: React Router v6+
- **HTTP Client**: Centralized typed API client (`src/api/client.ts`) with in-memory access token, automatic 401 refresh-token rotation, and request deduplication.
- **Mapping (Phase 3)**: `leaflet` + `react-leaflet` with OpenStreetMap tiles.

## 2. Directory Structure (`frontend/`)
```text
frontend/
  index.html
  package.json
  tsconfig.json
  vite.config.ts          # Dev proxy /api -> http://localhost:8000 and /health -> http://localhost:8000
  tailwind.config.js
  src/
    main.tsx
    App.tsx               # Routes + AuthProvider
    api/
      client.ts           # Fetch/Axios wrapper with JWT + refresh rotation
      types.ts            # Exact TypeScript mirrors of Pydantic v2 schemas
      auth.ts
      identity.ts
      location.ts
      osint.ts
      ai.ts
      investigate.ts
    context/
      AuthContext.tsx
    components/
      layout/
        AppShell.tsx      # Clean top/side navigation, user menu, logout
        ProtectedRoute.tsx
      common/
        Badge.tsx         # Confidence & VerificationStatus badges
        EmptyState.tsx
        ErrorAlert.tsx
        LoadingSpinner.tsx
      intelligence/
        UnifiedSearchBar.tsx
        FindingCard.tsx   # Phase 2 expandable evidence + provenance + limitations
        LocationMap.tsx   # Phase 3 Leaflet map with accuracy circles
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
      HistoryPage.tsx
      SettingsPage.tsx
```

## 3. Design & UX Principles
- **Light-Theme Palette**: Slate/neutral surfaces (`#F8FAFC` background, `#FFFFFF` cards, `#0F172A` primary text), indigo/blue primary actions (`#2563EB`), semantic status colors (`VERIFIED` emerald, `HIGH` blue, `MEDIUM` amber, `LOW`/`UNVERIFIED` slate/rose).
- **Evidence Transparency**: Every finding card explicitly separates `directly_observed_fact`, `provider_reported_info`, `derived_conclusion`, and `ai_interpretation`, and always renders `limitations`.
- **No Fake Data**: Empty states clearly explain why data is absent (e.g., GeoLite2 unconfigured, Ollama offline, or no active GPS consent).
