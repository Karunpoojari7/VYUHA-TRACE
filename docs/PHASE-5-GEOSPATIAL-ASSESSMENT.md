# PHASE 5 GEOSPATIAL ASSESSMENT — Interactive Intelligence Map

## 1. Existing Geospatial Capabilities Inspected
- **Backend PostGIS (`backend/app/services/location/models.py`)**:
  - `LocationEvent` stores `GEOGRAPHY(POINT, 4326)`, `latitude`, `longitude`, `accuracy_meters`, `uncertainty_radius_km`, `source_type` (`authorized_gps`, `ip_geolocation`, `public_evidence`), `precision_level`, `verification_status`, `captured_at`, `received_at`, `retention_expires_at`.
- **Backend Location API (`backend/app/services/location/router.py`)**:
  - `GET /api/v1/location/me/latest`, `GET /api/v1/location/me/history`, `POST /api/v1/location/ip`, `POST /api/v1/location/evidence`, `GET /api/v1/location/devices`, `GET /api/v1/location/consent`, `GET /api/v1/location/sessions`.
- **Backend Unified Investigation (`backend/app/api/investigate.py`)**:
  - Returns `location` assessment object and `findings[]` (which may include `maxmind_geolite2` approximate IP coordinates if `GEOIP_DB_PATH` is configured).
- **Frontend (`LocationPage.tsx`, `InvestigationResultsPage.tsx`)**:
  - Currently displays raw JSON and tabular lat/lon text without an interactive map, legend, accuracy circles, or date/device history filtering.

## 2. Identified Gaps
1. No interactive map component (`IntelligenceMap.tsx`).
2. No visual distinction between `authorized_gps` (tight accuracy ring) and `ip_geolocation` (large dashed uncertainty ring + explicit warning).
3. No map integration on `InvestigationResultsPage.tsx` linking markers back to `finding_id` and `investigation_id`.
4. `LocationPage.tsx` history lacks date filtering, device filtering, and visual GPS accuracy/session context.
