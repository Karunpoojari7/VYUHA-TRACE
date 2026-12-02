import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { AlertTriangle, Compass, Info, MapPin } from "lucide-react";
import type { GeoMarkerPoint, LocationSourceClassification } from "../../utils/geospatial";
import { Badge, confidenceVariant } from "../common/Badge";
import { EmptyState } from "../common/EmptyState";

const TILE_URL =
  import.meta.env.VITE_MAP_TILE_URL || "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";

const CLASS_STYLE: Record<
  LocationSourceClassification,
  { color: string; fillColor: string; label: string; dashed: boolean }
> = {
  authorized_gps: {
    color: "#059669",
    fillColor: "#10B981",
    label: "Authorized GPS",
    dashed: false,
  },
  ip_geolocation: {
    color: "#D97706",
    fillColor: "#F59E0B",
    label: "Approximate IP Geolocation",
    dashed: true,
  },
  public_evidence: {
    color: "#2563EB",
    fillColor: "#3B82F6",
    label: "Public Evidence",
    dashed: false,
  },
  user_submitted: {
    color: "#4F46E5",
    fillColor: "#6366F1",
    label: "User-Submitted Evidence",
    dashed: false,
  },
};

export const IntelligenceMap: React.FC<{
  points: GeoMarkerPoint[];
  title?: string;
  onSelectFinding?: (findingId: string) => void;
}> = ({ points, title = "Geospatial Intelligence Map", onSelectFinding }) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const [selected, setSelected] = useState<GeoMarkerPoint | null>(points[0] ?? null);

  useEffect(() => {
    setSelected(points[0] ?? null);
  }, [points]);

  useEffect(() => {
    if (!containerRef.current || points.length === 0) return;

    if (mapRef.current) {
      mapRef.current.remove();
      mapRef.current = null;
    }

    const first = points[0];
    const map = L.map(containerRef.current, {
      center: [first.latitude, first.longitude],
      zoom: first.classification === "ip_geolocation" ? 9 : 13,
    });
    mapRef.current = map;

    L.tileLayer(TILE_URL, {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);

    const bounds = L.latLngBounds([]);

    for (const pt of points) {
      const style = CLASS_STYLE[pt.classification];
      const latlng: L.LatLngTuple = [pt.latitude, pt.longitude];
      bounds.extend(latlng);

      // Accuracy / uncertainty ring
      const radiusMeters =
        pt.classification === "ip_geolocation"
          ? Math.max((pt.uncertaintyRadiusKm ?? 25) * 1000, 5000)
          : pt.accuracyMeters ?? 25;

      L.circle(latlng, {
        radius: radiusMeters,
        color: style.color,
        fillColor: style.fillColor,
        fillOpacity: pt.classification === "ip_geolocation" ? 0.1 : 0.18,
        weight: 2,
        dashArray: style.dashed ? "6 6" : undefined,
      }).addTo(map);

      const marker = L.circleMarker(latlng, {
        radius: 8,
        color: "#FFFFFF",
        weight: 2,
        fillColor: style.color,
        fillOpacity: 1,
      }).addTo(map);

      marker.on("click", () => setSelected(pt));
    }

    if (points.length > 1) {
      map.fitBounds(bounds.pad(0.2));
    }

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [points]);

  if (points.length === 0) {
    return (
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-3">
        <div className="flex items-center gap-2">
          <Compass className="h-4 w-4 text-blue-600" />
          <h2 className="text-base font-semibold text-slate-900">{title}</h2>
        </div>
        <EmptyState
          title="No legitimate geospatial evidence available"
          description="VYUHA TRACE never manufactures map coordinates from phone numbers, emails, usernames, or domains without explicit geospatial evidence."
        />
      </section>
    );
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <MapPin className="h-4 w-4 text-blue-600" />
          <h2 className="text-base font-semibold text-slate-900">
            {title} ({points.length})
          </h2>
        </div>

        {/* Legend */}
        <div className="flex flex-wrap items-center gap-3 text-xs text-slate-600">
          {Object.entries(CLASS_STYLE).map(([key, cfg]) => (
            <span key={key} className="inline-flex items-center gap-1.5">
              <span
                className="inline-block h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: cfg.color }}
              />
              {cfg.label}
            </span>
          ))}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div
          ref={containerRef}
          aria-label="Interactive Intelligence Map"
          className="h-80 w-full rounded-xl border border-slate-200 lg:col-span-2"
        />

        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs space-y-3">
          {selected ? (
            <>
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-900">{selected.label}</span>
                <Badge variant={confidenceVariant(selected.confidence)}>
                  {selected.confidence}
                </Badge>
              </div>

              {selected.classification === "ip_geolocation" && (
                <div className="flex items-start gap-1.5 rounded-lg border border-amber-200 bg-amber-50 p-2 text-amber-900">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <span>Approximate IP geolocation — NOT exact device or person location.</span>
                </div>
              )}

              <dl className="space-y-1.5 text-slate-600">
                <div>
                  <dt className="text-[11px] text-slate-400">Coordinates</dt>
                  <dd className="font-mono font-semibold text-slate-900">
                    {selected.latitude.toFixed(5)}, {selected.longitude.toFixed(5)}
                  </dd>
                </div>
                <div>
                  <dt className="text-[11px] text-slate-400">Source Type</dt>
                  <dd>{selected.sourceName}</dd>
                </div>
                <div>
                  <dt className="text-[11px] text-slate-400">Accuracy / Uncertainty</dt>
                  <dd>
                    {selected.accuracyMeters != null
                      ? `±${selected.accuracyMeters} meters (GPS)`
                      : selected.uncertaintyRadiusKm != null
                        ? `~${selected.uncertaintyRadiusKm} km radius (IP)`
                        : "Not specified"}
                  </dd>
                </div>
                <div>
                  <dt className="text-[11px] text-slate-400">Collected</dt>
                  <dd>{new Date(selected.collectedAt).toLocaleString()}</dd>
                </div>
                {selected.observedAt && (
                  <div>
                    <dt className="text-[11px] text-slate-400">Observed</dt>
                    <dd>{new Date(selected.observedAt).toLocaleString()}</dd>
                  </div>
                )}
                {selected.findingId && (
                  <div>
                    <dt className="text-[11px] text-slate-400">Supporting Finding</dt>
                    <dd className="font-mono text-[11px]">{selected.findingId}</dd>
                  </div>
                )}
              </dl>

              {selected.limitations.length > 0 && (
                <div className="flex items-start gap-1.5 rounded-lg bg-white p-2 text-slate-600">
                  <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
                  <span>{selected.limitations[0]}</span>
                </div>
              )}

              {selected.findingId && onSelectFinding && (
                <button
                  type="button"
                  onClick={() => onSelectFinding(selected.findingId!)}
                  className="w-full rounded-lg bg-blue-600 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                >
                  Jump to Supporting Evidence
                </button>
              )}
            </>
          ) : (
            <p className="text-slate-500">Select a marker on the map to inspect details.</p>
          )}
        </div>
      </div>
    </section>
  );
};
