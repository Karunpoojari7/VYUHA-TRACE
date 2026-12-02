import React, { useMemo, useState } from "react";
import { Clock } from "lucide-react";
import type { IntelligenceFinding } from "../../api/types";
import { Badge, formatVerificationLabel, verificationVariant } from "../common/Badge";
import { EmptyState } from "../common/EmptyState";

export interface TimelineEventItem {
  id: string;
  eventType: "investigation" | "observation" | "collection";
  description: string;
  source: string;
  observedAt: string | null;
  collectedAt: string;
  findingId: string | null;
  verificationStatus: string;
}

export function buildTimelineEvents(
  findings: IntelligenceFinding[],
  createdAt?: string | null,
  completedAt?: string | null
): TimelineEventItem[] {
  const items: TimelineEventItem[] = [];

  if (createdAt) {
    items.push({
      id: "inv-created",
      eventType: "investigation",
      description: "Investigation initiated",
      source: "vyuha_pipeline",
      observedAt: null,
      collectedAt: createdAt,
      findingId: null,
      verificationStatus: "verified",
    });
  }

  for (const f of findings) {
    items.push({
      id: `col-${f.finding_id}`,
      eventType: f.observed_at ? "observation" : "collection",
      description: `${f.source_name}: ${f.source_reference}`,
      source: f.source_name,
      observedAt: f.observed_at,
      collectedAt: f.collected_at,
      findingId: f.finding_id,
      verificationStatus: f.verification_status,
    });
  }

  if (completedAt) {
    items.push({
      id: "inv-completed",
      eventType: "investigation",
      description: "Investigation completed",
      source: "vyuha_pipeline",
      observedAt: null,
      collectedAt: completedAt,
      findingId: null,
      verificationStatus: "verified",
    });
  }

  return items.sort(
    (a, b) => new Date(a.collectedAt).getTime() - new Date(b.collectedAt).getTime()
  );
}

export const InvestigationTimeline: React.FC<{
  findings: IntelligenceFinding[];
  createdAt?: string | null;
  completedAt?: string | null;
}> = ({ findings, createdAt, completedAt }) => {
  const [sourceFilter, setSourceFilter] = useState("all");
  const [typeFilter, setTypeFilter] = useState("all");

  const events = useMemo(
    () => buildTimelineEvents(findings, createdAt, completedAt),
    [findings, createdAt, completedAt]
  );

  const sources = useMemo(() => Array.from(new Set(events.map((e) => e.source))).sort(), [events]);

  const filtered = useMemo(
    () =>
      events.filter((e) => {
        if (sourceFilter !== "all" && e.source !== sourceFilter) return false;
        if (typeFilter !== "all" && e.eventType !== typeFilter) return false;
        return true;
      }),
    [events, sourceFilter, typeFilter]
  );

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Clock className="h-4 w-4 text-slate-500" />
          <h2 className="text-base font-semibold text-slate-900">
            Investigation Timeline ({filtered.length})
          </h2>
        </div>

        <div className="flex flex-wrap gap-2">
          <select
            aria-label="Filter timeline by source"
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
            className="rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs"
          >
            <option value="all">All sources</option>
            {sources.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter timeline by event type"
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs"
          >
            <option value="all">All events</option>
            <option value="investigation">Investigation</option>
            <option value="observation">Observation</option>
            <option value="collection">Collection</option>
          </select>
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState title="No timeline events" description="No events match the selected filters." />
      ) : (
        <ol className="space-y-4 border-l-2 border-slate-200 pl-4 text-xs">
          {filtered.map((ev) => (
            <li key={ev.id} className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-semibold text-slate-900">{ev.source}</span>
                <Badge variant={verificationVariant(ev.verificationStatus)}>
                  {formatVerificationLabel(ev.verificationStatus)}
                </Badge>
                <span className="text-slate-500">
                  Collected: {new Date(ev.collectedAt).toLocaleString()}
                </span>
                {ev.observedAt && (
                  <span className="text-slate-500">
                    • Observed: {new Date(ev.observedAt).toLocaleString()}
                  </span>
                )}
              </div>
              <p className="font-mono text-[11px] text-slate-600 break-all">{ev.description}</p>
              {ev.findingId && (
                <p className="font-mono text-[10px] text-slate-400">Finding ID: {ev.findingId}</p>
              )}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
};
