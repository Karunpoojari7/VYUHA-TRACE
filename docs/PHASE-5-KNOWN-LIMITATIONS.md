# PHASE 5 KNOWN LIMITATIONS

1. **Map Tile Connectivity**: Default OpenStreetMap tiles (`https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png`) require client internet access; air-gapped or private deployments should set `VITE_MAP_TILE_URL` to a self-hosted XYZ tile server.
2. **Leaflet in JSDOM Tests**: Vitest runs in JSDOM without a full layout engine, so `leaflet` map rendering calls are mocked in `phase5Map.test.tsx` while all React UI states, coordinate extraction, classification logic, and marker detail panels are tested against real component DOM output.
3. **Marker Clustering**: Individual markers and accuracy rings are rendered directly; high-density (>500 points) clustering can be added with `leaflet.markercluster` if needed in future releases.
