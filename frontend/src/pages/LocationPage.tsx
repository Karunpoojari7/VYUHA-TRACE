import React, { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, MapPin, Play, Plus, ShieldCheck, Square, Trash2 } from "lucide-react";
import { extractErrorMessage } from "../api/client";
import { locationApi } from "../api/location";
import type { IPGeolocationResponse } from "../api/types";
import { Badge } from "../components/common/Badge";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorAlert } from "../components/common/ErrorAlert";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { IntelligenceMap } from "../components/intelligence/IntelligenceMap";
import { mapLocationEventsToGeoPoints } from "../utils/geospatial";

export const LocationPage: React.FC = () => {
  const qc = useQueryClient();
  const [error, setError] = useState<string | null>(null);

  const [deviceName, setDeviceName] = useState("");
  const [deviceIdent, setDeviceIdent] = useState("");
  const [consentPurpose, setConsentPurpose] = useState("Authorized personal safety sharing");
  const [selectedDeviceId, setSelectedDeviceId] = useState("");
  const [selectedConsentId, setSelectedConsentId] = useState("");

  const [gpsSessionId, setGpsSessionId] = useState("");
  const [gpsDeviceId, setGpsDeviceId] = useState("");
  const [lat, setLat] = useState("12.9716");
  const [lon, setLon] = useState("77.5946");
  const [acc, setAcc] = useState("10");

  const [ipAddr, setIpAddr] = useState("");
  const [ipGeo, setIpGeo] = useState<IPGeolocationResponse | null>(null);

  const [evUrl, setEvUrl] = useState("");
  const [evLat, setEvLat] = useState("");
  const [evLon, setEvLon] = useState("");
  const [evDesc, setEvDesc] = useState("");
  const [historyDateFrom, setHistoryDateFrom] = useState("");
  const [historyDateTo, setHistoryDateTo] = useState("");
  const [historySourceFilter, setHistorySourceFilter] = useState("all");

  const devicesQ = useQuery({ queryKey: ["location", "devices"], queryFn: locationApi.listDevices });
  const consentsQ = useQuery({ queryKey: ["location", "consents"], queryFn: locationApi.listConsents });
  const sessionsQ = useQuery({ queryKey: ["location", "sessions"], queryFn: locationApi.listSessions });
  const latestQ = useQuery({
    queryKey: ["location", "latest"],
    queryFn: locationApi.getLatest,
    retry: false,
  });
  const historyQ = useQuery({ queryKey: ["location", "history"], queryFn: () => locationApi.getHistory(50) });

  const filteredHistory = useMemo(() => {
    return (historyQ.data ?? []).filter((ev) => {
      if (historySourceFilter !== "all" && ev.source_type !== historySourceFilter) return false;
      const t = new Date(ev.captured_at).getTime();
      if (historyDateFrom && t < new Date(historyDateFrom).getTime()) return false;
      if (historyDateTo && t > new Date(historyDateTo).getTime() + 86_400_000) return false;
      return true;
    });
  }, [historyQ.data, historySourceFilter, historyDateFrom, historyDateTo]);

  const mapPoints = useMemo(() => {
    const pts = mapLocationEventsToGeoPoints(filteredHistory);
    if (
      ipGeo &&
      ipGeo.available &&
      typeof ipGeo.approximate_latitude === "number" &&
      typeof ipGeo.approximate_longitude === "number"
    ) {
      pts.unshift({
        id: `ip-geo-${ipGeo.ip_address}`,
        classification: "ip_geolocation",
        label: `IP Geolocation (${ipGeo.ip_address})`,
        latitude: ipGeo.approximate_latitude,
        longitude: ipGeo.approximate_longitude,
        accuracyMeters: null,
        uncertaintyRadiusKm: ipGeo.uncertainty_radius_km ?? 25,
        observedAt: ipGeo.collected_at ?? null,
        collectedAt: ipGeo.collected_at ?? new Date().toISOString(),
        confidence: "MEDIUM",
        limitations: ipGeo.limitations ?? ["Approximate IP geolocation only."],
        findingId: null,
        investigationId: null,
        sourceName: ipGeo.provider ?? "MaxMind GeoLite2",
      });
    }
    return pts;
  }, [filteredHistory, ipGeo]);

  const invalidateAll = () => {
    qc.invalidateQueries({ queryKey: ["location"] });
  };

  const regDeviceMut = useMutation({
    mutationFn: () =>
      locationApi.registerDevice({
        device_name: deviceName.trim(),
        device_type: "web",
        device_identifier: deviceIdent.trim(),
      }),
    onSuccess: (d) => {
      setDeviceName("");
      setDeviceIdent("");
      setSelectedDeviceId(d.id);
      setGpsDeviceId(d.id);
      invalidateAll();
    },
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const grantConsentMut = useMutation({
    mutationFn: () =>
      locationApi.grantConsent({
        purpose: consentPurpose.trim(),
        device_id: selectedDeviceId || null,
        expires_in_hours: 24,
      }),
    onSuccess: (c) => {
      setSelectedConsentId(c.id);
      invalidateAll();
    },
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const revokeConsentMut = useMutation({
    mutationFn: (id: string) => locationApi.revokeConsent(id),
    onSuccess: invalidateAll,
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const startSessionMut = useMutation({
    mutationFn: () =>
      locationApi.startSession({
        device_id: selectedDeviceId,
        consent_id: selectedConsentId,
        duration_hours: 4,
      }),
    onSuccess: (s) => {
      setGpsSessionId(s.id);
      setGpsDeviceId(s.device_id);
      invalidateAll();
    },
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const stopSessionMut = useMutation({
    mutationFn: (id: string) => locationApi.stopSession(id),
    onSuccess: invalidateAll,
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const ingestGpsMut = useMutation({
    mutationFn: () =>
      locationApi.ingestGps({
        session_id: gpsSessionId,
        device_id: gpsDeviceId,
        latitude: Number(lat),
        longitude: Number(lon),
        accuracy_meters: Number(acc),
        captured_at: new Date().toISOString(),
      }),
    onSuccess: invalidateAll,
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const ipGeoMut = useMutation({
    mutationFn: () => locationApi.geolocateIp(ipAddr.trim()),
    onSuccess: setIpGeo,
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const evidenceMut = useMutation({
    mutationFn: () =>
      locationApi.submitEvidence({
        source_url: evUrl.trim(),
        latitude: Number(evLat),
        longitude: Number(evLon),
        description: evDesc.trim() || null,
      }),
    onSuccess: () => {
      setEvUrl("");
      setEvLat("");
      setEvLon("");
      setEvDesc("");
      invalidateAll();
    },
    onError: (e) => setError(extractErrorMessage(e)),
  });

  return (
    <div className="space-y-8">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-blue-50 p-2.5 text-blue-600">
          <MapPin className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Location Intelligence</h1>
          <p className="text-sm text-slate-500">
            Explicit consent-based GPS sharing, approximate IP geolocation, and owner-only history.
          </p>
        </div>
      </div>

      <div className="flex items-start gap-2.5 rounded-xl border border-blue-200 bg-blue-50/70 px-4 py-3 text-xs text-blue-900">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-blue-600" />
        <span>
          <strong>Privacy &amp; Precision Boundary:</strong> Precise GPS requires an owned device,
          active consent, and an active sharing session. Revoking consent stops GPS ingestion
          immediately. IP geolocation is approximate only and never represents exact person location.
        </span>
      </div>

      {error && <ErrorAlert message={error} onDismiss={() => setError(null)} />}

      {latestQ.data && (
        <section className="rounded-2xl border border-emerald-200 bg-emerald-50/40 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-700">
                Latest Authorized Location
              </p>
              <p className="mt-1 font-mono text-base font-bold text-slate-900">
                {latestQ.data.latitude.toFixed(6)}, {latestQ.data.longitude.toFixed(6)}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <Badge variant="verified">{latestQ.data.precision_level}</Badge>
              {latestQ.data.accuracy_meters != null && (
                <Badge variant="neutral">±{latestQ.data.accuracy_meters}m</Badge>
              )}
              <span className="text-slate-600">
                Captured: {new Date(latestQ.data.captured_at).toLocaleString()}
              </span>
            </div>
          </div>
        </section>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <h2 className="text-base font-semibold text-slate-900">1. Register Device &amp; Grant Consent</h2>
          <div className="grid gap-2 sm:grid-cols-3">
            <input
              type="text"
              placeholder="Device name"
              value={deviceName}
              onChange={(e) => setDeviceName(e.target.value)}
              className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="Device ID (min 4 chars)"
              value={deviceIdent}
              onChange={(e) => setDeviceIdent(e.target.value)}
              className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
            <button
              type="button"
              onClick={() => regDeviceMut.mutate()}
              disabled={!deviceName.trim() || deviceIdent.trim().length < 4}
              className="inline-flex items-center justify-center gap-1 rounded-xl bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              <Plus className="h-3.5 w-3.5" />
              Register
            </button>
          </div>

          <div className="grid gap-2 sm:grid-cols-3">
            <select
              value={selectedDeviceId}
              onChange={(e) => setSelectedDeviceId(e.target.value)}
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs"
            >
              <option value="">Select device...</option>
              {devicesQ.data?.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.device_name}
                </option>
              ))}
            </select>
            <input
              type="text"
              value={consentPurpose}
              onChange={(e) => setConsentPurpose(e.target.value)}
              className="rounded-xl border border-slate-200 px-3 py-2 text-xs"
            />
            <button
              type="button"
              onClick={() => grantConsentMut.mutate()}
              className="rounded-xl bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              Grant Consent (24h)
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
            <select
              value={selectedConsentId}
              onChange={(e) => setSelectedConsentId(e.target.value)}
              className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs"
            >
              <option value="">Select active consent...</option>
              {consentsQ.data
                ?.filter((c) => !c.revoked_at)
                .map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.purpose} ({c.id.slice(0, 8)})
                  </option>
                ))}
            </select>
            <button
              type="button"
              onClick={() => startSessionMut.mutate()}
              disabled={!selectedDeviceId || !selectedConsentId}
              className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" />
              Start Session
            </button>
            {selectedConsentId && (
              <button
                type="button"
                onClick={() => revokeConsentMut.mutate(selectedConsentId)}
                className="inline-flex items-center gap-1 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Revoke
              </button>
            )}
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <h2 className="text-base font-semibold text-slate-900">2. Authorized GPS &amp; IP Geolocation</h2>
          <div className="grid gap-2 sm:grid-cols-4">
            <input
              type="text"
              placeholder="Latitude"
              value={lat}
              onChange={(e) => setLat(e.target.value)}
              className="rounded-xl border border-slate-200 px-3 py-2 text-xs"
            />
            <input
              type="text"
              placeholder="Longitude"
              value={lon}
              onChange={(e) => setLon(e.target.value)}
              className="rounded-xl border border-slate-200 px-3 py-2 text-xs"
            />
            <input
              type="text"
              placeholder="Accuracy (m)"
              value={acc}
              onChange={(e) => setAcc(e.target.value)}
              className="rounded-xl border border-slate-200 px-3 py-2 text-xs"
            />
            <button
              type="button"
              onClick={() => ingestGpsMut.mutate()}
              disabled={!gpsSessionId || !gpsDeviceId}
              className="rounded-xl bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              Submit GPS
            </button>
          </div>

          <div className="border-t border-slate-100 pt-3">
            <div className="flex gap-2">
              <input
                type="text"
                placeholder="Public IP (e.g. 8.8.8.8)"
                value={ipAddr}
                onChange={(e) => setIpAddr(e.target.value)}
                className="flex-1 rounded-xl border border-slate-200 px-3 py-2 text-xs"
              />
              <button
                type="button"
                onClick={() => ipGeoMut.mutate()}
                disabled={!ipAddr.trim()}
                className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                Geolocate IP
              </button>
            </div>
            {ipGeo && (
              <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                <div className="flex items-center gap-1.5 font-semibold">
                  <AlertTriangle className="h-3.5 w-3.5" />
                  Approximate IP Geolocation ({ipGeo.precision})
                </div>
                <pre className="mt-1.5 overflow-auto font-mono text-[11px]">
                  {JSON.stringify(ipGeo, null, 2)}
                </pre>
              </div>
            )}
          </div>
        </section>
      </div>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <h2 className="text-base font-semibold text-slate-900">3. Submit Public Location Evidence</h2>
        <div className="grid gap-2 sm:grid-cols-5">
          <input
            type="url"
            placeholder="Source URL (https://...)"
            value={evUrl}
            onChange={(e) => setEvUrl(e.target.value)}
            className="sm:col-span-2 rounded-xl border border-slate-200 px-3 py-2 text-xs"
          />
          <input
            type="text"
            placeholder="Latitude"
            value={evLat}
            onChange={(e) => setEvLat(e.target.value)}
            className="rounded-xl border border-slate-200 px-3 py-2 text-xs"
          />
          <input
            type="text"
            placeholder="Longitude"
            value={evLon}
            onChange={(e) => setEvLon(e.target.value)}
            className="rounded-xl border border-slate-200 px-3 py-2 text-xs"
          />
          <button
            type="button"
            onClick={() => evidenceMut.mutate()}
            disabled={!evUrl.trim() || !evLat.trim() || !evLon.trim()}
            className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
          >
            Record Evidence
          </button>
        </div>
        <input
          type="text"
          placeholder="Optional provenance description..."
          value={evDesc}
          onChange={(e) => setEvDesc(e.target.value)}
          className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs"
        />
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-base font-semibold text-slate-900">Sharing Sessions</h2>
        {sessionsQ.isLoading ? (
          <LoadingSpinner />
        ) : !sessionsQ.data?.length ? (
          <EmptyState title="No sharing sessions" description="Start a session above after granting consent." />
        ) : (
          <div className="divide-y divide-slate-100 text-xs">
            {sessionsQ.data.map((s) => (
              <div key={s.id} className="flex flex-wrap items-center justify-between gap-3 py-2.5">
                <div>
                  <span className="font-mono text-slate-700">{s.id}</span>
                  <span className="ml-2 text-slate-500">
                    Expires: {new Date(s.expires_at).toLocaleString()}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant={s.status === "active" ? "verified" : "unverified"}>{s.status}</Badge>
                  {s.status === "active" && (
                    <button
                      type="button"
                      onClick={() => stopSessionMut.mutate(s.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 font-medium text-rose-700"
                    >
                      <Square className="h-3 w-3" />
                      Stop
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-slate-900">
            My Authorized Location History ({filteredHistory.length})
          </h2>
          <div className="flex flex-wrap gap-2 text-xs">
            <select
              aria-label="Filter location history by source"
              value={historySourceFilter}
              onChange={(e) => setHistorySourceFilter(e.target.value)}
              className="rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5"
            >
              <option value="all">All sources</option>
              <option value="authorized_gps">Authorized GPS</option>
              <option value="public_evidence">Public Evidence</option>
            </select>
            <input
              type="date"
              aria-label="Location history from date"
              value={historyDateFrom}
              onChange={(e) => setHistoryDateFrom(e.target.value)}
              className="rounded-xl border border-slate-200 px-2.5 py-1.5"
            />
            <input
              type="date"
              aria-label="Location history to date"
              value={historyDateTo}
              onChange={(e) => setHistoryDateTo(e.target.value)}
              className="rounded-xl border border-slate-200 px-2.5 py-1.5"
            />
          </div>
        </div>

        {historyQ.isLoading ? (
          <LoadingSpinner />
        ) : !filteredHistory.length ? (
          <EmptyState title="No location events recorded" description="Authorized GPS or public evidence events will appear here." />
        ) : (
          <div className="divide-y divide-slate-100 text-xs">
            {filteredHistory.map((ev) => (
              <div key={ev.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <div>
                  <span className="font-mono font-semibold text-slate-900">
                    {ev.latitude.toFixed(5)}, {ev.longitude.toFixed(5)}
                  </span>
                  <span className="ml-2 text-slate-500">
                    ({ev.source_type} • {ev.precision_level}
                    {ev.accuracy_meters != null ? ` • ±${ev.accuracy_meters}m` : ""})
                  </span>
                </div>
                <span className="text-slate-500">{new Date(ev.captured_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        )}
      </section>

      <IntelligenceMap points={mapPoints} title="Authorized Location &amp; Evidence Map" />
    </div>
  );
};
