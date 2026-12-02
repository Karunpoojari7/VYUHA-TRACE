import type {
  IntelligenceFinding,
  InvestigateResponse,
  LocationEventResponse,
} from "../api/types";

export type LocationSourceClassification =
  | "authorized_gps"
  | "ip_geolocation"
  | "public_evidence"
  | "user_submitted";

export interface GeoMarkerPoint {
  id: string;
  classification: LocationSourceClassification;
  label: string;
  latitude: number;
  longitude: number;
  accuracyMeters: number | null;
  uncertaintyRadiusKm: number | null;
  observedAt: string | null;
  collectedAt: string;
  confidence: string;
  limitations: string[];
  findingId: string | null;
  investigationId: string | null;
  sourceName: string;
}

function isValidCoord(lat: unknown, lon: unknown): lat is number {
  return (
    typeof lat === "number" &&
    typeof lon === "number" &&
    Number.isFinite(lat) &&
    Number.isFinite(lon) &&
    lat >= -90 &&
    lat <= 90 &&
    lon >= -180 &&
    lon <= 180
  );
}

export function extractGeoPointsFromInvestigation(
  inv: InvestigateResponse,
  findings: IntelligenceFinding[]
): GeoMarkerPoint[] {
  const points: GeoMarkerPoint[] = [];

  // 1. Check unified investigation.location (only if available === true and finite coords)
  const loc = inv.location;
  if (loc && loc.available === true) {
    const lat = loc.latitude ?? loc.approximate_latitude;
    const lon = loc.longitude ?? loc.approximate_longitude;
    if (isValidCoord(lat, lon)) {
      const isIp = loc.precision === "approximate";
      points.push({
        id: `inv-loc-${inv.investigation_id}`,
        classification: isIp ? "ip_geolocation" : "authorized_gps",
        label: isIp ? "Approximate IP Geolocation" : "Authorized Device GPS",
        latitude: Number(lat),
        longitude: Number(lon),
        accuracyMeters: typeof loc.accuracy_meters === "number" ? loc.accuracy_meters : null,
        uncertaintyRadiusKm:
          typeof loc.uncertainty_radius_km === "number" ? loc.uncertainty_radius_km : null,
        observedAt: typeof loc.captured_at === "string" ? loc.captured_at : null,
        collectedAt:
          typeof loc.collected_at === "string"
            ? loc.collected_at
            : inv.completed_at ?? new Date().toISOString(),
        confidence: isIp ? "MEDIUM" : "VERIFIED",
        limitations: isIp
          ? ["IP geolocation is approximate (city/ISP level) and never represents exact person location."]
          : ["Captured from authenticated device with explicit user consent."],
        findingId: null,
        investigationId: inv.investigation_id,
        sourceName: typeof loc.provider === "string" ? loc.provider : "location_service",
      });
    }
  }

  // 2. Check findings for explicit coordinates (e.g. maxmind_geolite2)
  for (const f of findings) {
    const d = f.data;
    const lat = d.latitude ?? d.approximate_latitude;
    const lon = d.longitude ?? d.approximate_longitude;
    if (isValidCoord(lat, lon)) {
      const isIp =
        f.source_name.includes("geoip") ||
        f.source_name.includes("geolite") ||
        d.precision === "approximate_ip_geolocation";
      points.push({
        id: `finding-geo-${f.finding_id}`,
        classification: isIp ? "ip_geolocation" : "public_evidence",
        label: isIp ? "Approximate IP Geolocation (Finding)" : f.source_name,
        latitude: Number(lat),
        longitude: Number(lon),
        accuracyMeters: typeof d.accuracy_meters === "number" ? d.accuracy_meters : null,
        uncertaintyRadiusKm:
          typeof d.accuracy_radius_km === "number"
            ? d.accuracy_radius_km
            : typeof d.uncertainty_radius_km === "number"
              ? d.uncertainty_radius_km
              : null,
        observedAt: f.observed_at,
        collectedAt: f.collected_at,
        confidence: f.confidence_level,
        limitations: f.limitations,
        findingId: f.finding_id,
        investigationId: f.investigation_id ?? inv.investigation_id,
        sourceName: f.source_name,
      });
    }
  }

  return points;
}

export function mapLocationEventsToGeoPoints(events: LocationEventResponse[]): GeoMarkerPoint[] {
  return events
    .filter((ev) => isValidCoord(ev.latitude, ev.longitude))
    .map((ev) => {
      let classification: LocationSourceClassification = "user_submitted";
      if (ev.source_type === "authorized_gps") classification = "authorized_gps";
      else if (ev.source_type === "ip_geolocation") classification = "ip_geolocation";
      else if (ev.source_type === "public_evidence") classification = "public_evidence";

      return {
        id: ev.id,
        classification,
        label:
          classification === "authorized_gps"
            ? "Authorized GPS"
            : classification === "ip_geolocation"
              ? "Approximate IP Geolocation"
              : "Public Geospatial Evidence",
        latitude: ev.latitude,
        longitude: ev.longitude,
        accuracyMeters: ev.accuracy_meters,
        uncertaintyRadiusKm: ev.uncertainty_radius_km,
        observedAt: ev.captured_at,
        collectedAt: ev.received_at,
        confidence: ev.verification_status.toUpperCase(),
        limitations:
          classification === "ip_geolocation"
            ? ["Approximate IP geolocation only."]
            : classification === "public_evidence"
              ? ["User-submitted public geospatial evidence; not verified as live location."]
              : ["Captured with explicit user consent."],
        findingId: null,
        investigationId: null,
        sourceName: ev.source_type,
      };
    });
}
