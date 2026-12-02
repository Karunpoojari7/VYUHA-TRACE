# PHASE 5 MAP ARCHITECTURE — VYUHA TRACE

## 1. Mapping Library Selection: Leaflet (`leaflet`)
- **Why Leaflet over MapLibre GL JS**:
  - BSD-2-Clause open-source license, lightweight (~42 kB gzipped), no WebGL context requirement (runs reliably in all browsers and VMs), and clean imperative `L.map` / `L.circle` / `L.circleMarker` API with zero React 18 peer-dependency conflicts.
- **Map Tile Provider & Attribution**:
  - Default: OpenStreetMap standard tiles (`https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png`) with mandatory `© OpenStreetMap contributors` attribution.
  - Self-hosted override: Configurable via `VITE_MAP_TILE_URL` environment variable for air-gapped or self-hosted tile servers.

## 2. Location Classification Visual System
| Classification | Visual Marker | Accuracy / Uncertainty Ring |
|---|---|---|
| `authorized_gps` | Solid Emerald (`#059669`) circle marker | Solid emerald circle (`radius = accuracy_meters`) |
| `ip_geolocation` | Amber (`#D97706`) circle marker | Dashed amber circle (`radius = uncertainty_radius_km * 1000`, min 5000m) + warning |
| `public_evidence` | Solid Blue (`#2563EB`) circle marker | Optional dashed blue ring |
| `user_submitted` | Solid Indigo (`#4F46E5`) circle marker | Optional dashed indigo ring |

## 3. Strict Non-Fabrication Guardrail
`extractGeoPointsFromInvestigation(...)` **only** emits markers when finite `latitude` & `longitude` (or `approximate_latitude` & `approximate_longitude`) are explicitly present in backend responses. Phone numbers, IMEIs, emails, domains, and usernames **never** produce map markers.
