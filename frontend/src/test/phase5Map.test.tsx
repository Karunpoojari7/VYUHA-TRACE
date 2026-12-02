import "@testing-library/jest-dom/vitest";
import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";

// Mock leaflet for JSDOM
vi.mock("leaflet", () => {
  const mockChain = {
    addTo: vi.fn().mockReturnThis(),
    on: vi.fn().mockReturnThis(),
  };
  const mockMap = {
    remove: vi.fn(),
    fitBounds: vi.fn(),
  };
  return {
    default: {
      map: vi.fn(() => mockMap),
      tileLayer: vi.fn(() => mockChain),
      circle: vi.fn(() => mockChain),
      circleMarker: vi.fn(() => mockChain),
      latLngBounds: vi.fn(() => ({
        extend: vi.fn(),
        pad: vi.fn().mockReturnThis(),
      })),
    },
  };
});

import { IntelligenceMap } from "../components/intelligence/IntelligenceMap";
import {
  extractGeoPointsFromInvestigation,
  mapLocationEventsToGeoPoints,
} from "../utils/geospatial";
import type { IntelligenceFinding, InvestigateResponse, LocationEventResponse } from "../api/types";

describe("Phase 5 Interactive Intelligence Map & Geospatial Visualization", () => {
  it("never manufactures map markers from phone/domain/email without coordinates", () => {
    const inv: InvestigateResponse = {
      success: true,
      investigation_id: "inv-no-geo",
      status: "completed",
      input_type: "phone",
      identity: {},
      osint: { findings: [], sources: [] },
      location: {
        available: false,
        precision: "none",
        reason: "PHONE identifiers cannot independently reveal GPS location.",
      },
      ai_analysis: { summary: "Done", confidence: "high", limitations: [] },
    };

    const points = extractGeoPointsFromInvestigation(inv, []);
    expect(points).toHaveLength(0);

    render(<IntelligenceMap points={points} />);
    expect(screen.getByText(/No legitimate geospatial evidence available/i)).toBeInTheDocument();
  });

  it("distinguishes authorized GPS from approximate IP geolocation", () => {
    const geoIpFinding: IntelligenceFinding = {
      finding_id: "f-geoip-1",
      finding_type: "provider_reported_info",
      source_name: "maxmind_geolite2",
      source_reference: "geoip:8.8.8.8",
      observed_at: null,
      collected_at: "2026-12-02T10:00:00Z",
      verification_status: "partial",
      confidence_level: "MEDIUM",
      data: {
        approximate_latitude: 37.386,
        approximate_longitude: -122.0838,
        accuracy_radius_km: 50,
        precision: "approximate_ip_geolocation",
      },
      limitations: ["Approximate IP geolocation only."],
    };

    const inv: InvestigateResponse = {
      success: true,
      investigation_id: "inv-geo-1",
      status: "completed",
      input_type: "ip",
      identity: {},
      osint: { findings: [geoIpFinding], sources: ["maxmind_geolite2"] },
      location: {
        available: true,
        precision: "precise",
        latitude: 12.9716,
        longitude: 77.5946,
        accuracy_meters: 8,
        captured_at: "2026-12-02T10:05:00Z",
      },
      ai_analysis: { summary: "Geo test", confidence: "high", limitations: [] },
    };

    const points = extractGeoPointsFromInvestigation(inv, [geoIpFinding]);
    expect(points).toHaveLength(2);
    expect(points[0].classification).toBe("authorized_gps");
    expect(points[1].classification).toBe("ip_geolocation");
    expect(points[1].findingId).toBe("f-geoip-1");

    render(<IntelligenceMap points={[points[1]]} />);
    expect(screen.getByText(/Approximate IP geolocation — NOT exact device/i)).toBeInTheDocument();
    expect(screen.getByText(/f-geoip-1/)).toBeInTheDocument();
  });

  it("maps LocationEventResponse items preserving source classification", () => {
    const events: LocationEventResponse[] = [
      {
        id: "ev-1",
        source_type: "authorized_gps",
        precision_level: "precise",
        latitude: 12.9716,
        longitude: 77.5946,
        accuracy_meters: 6,
        uncertainty_radius_km: null,
        verification_status: "verified",
        captured_at: "2026-12-02T10:00:00Z",
        received_at: "2026-12-02T10:00:01Z",
        retention_expires_at: "2027-01-01T10:00:00Z",
        provenance: null,
      },
      {
        id: "ev-2",
        source_type: "public_evidence",
        precision_level: "public_evidence",
        latitude: 13.0,
        longitude: 77.6,
        accuracy_meters: null,
        uncertainty_radius_km: null,
        verification_status: "unverified",
        captured_at: "2026-12-02T10:05:00Z",
        received_at: "2026-12-02T10:05:01Z",
        retention_expires_at: "2027-01-01T10:05:00Z",
        provenance: { source_url: "https://example.com/post" },
      },
    ];

    const mapped = mapLocationEventsToGeoPoints(events);
    expect(mapped[0].classification).toBe("authorized_gps");
    expect(mapped[1].classification).toBe("public_evidence");
  });
});
