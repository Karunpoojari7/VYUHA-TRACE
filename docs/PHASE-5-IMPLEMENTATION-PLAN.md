# PHASE 5 IMPLEMENTATION PLAN

1. **Install `leaflet` & `@types/leaflet`** in `frontend/`.
2. **Create `frontend/src/utils/geospatial.ts`**:
   - Typed `GeoMarkerPoint` model with classification (`authorized_gps`, `ip_geolocation`, `public_evidence`, `user_submitted`), timestamps, accuracy, confidence, limitations, `findingId`, `investigationId`.
   - `extractGeoPointsFromInvestigation(...)` and `mapLocationEventsToGeoPoints(...)`.
3. **Create `frontend/src/components/intelligence/IntelligenceMap.tsx`**:
   - Interactive Leaflet map with zoom/pan, configurable tile URL + attribution, distinct markers & accuracy/uncertainty circles, interactive legend, selected-marker details card, and clean empty state.
4. **Integrate into `InvestigationResultsPage.tsx` and `LocationPage.tsx`**:
   - `InvestigationResultsPage.tsx`: Render Investigation Map when geospatial evidence exists (or clear empty state), linking markers to supporting `finding_id`.
   - `LocationPage.tsx`: Render Authorized Location History Map with date-from/date-to filters, device filter, consent/session status, and timeline.
5. **Test & Verify**:
   - Add `frontend/src/test/phase5Map.test.tsx`.
   - Run `npm run typecheck`, `npm run test`, `npm run build`, and `pytest -q`.
   - Write `PHASE-5-IMPLEMENTATION-REPORT.md`, `PHASE-5-VERIFICATION.md`, and `PHASE-5-KNOWN-LIMITATIONS.md`.
