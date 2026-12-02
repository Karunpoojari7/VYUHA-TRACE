import React, { useMemo, useState } from "react";
import { Filter, Search } from "lucide-react";
import type { IntelligenceFinding } from "../../api/types";
import { EmptyState } from "../common/EmptyState";
import { FindingCard } from "./FindingCard";

export const EvidenceExplorer: React.FC<{ findings: IntelligenceFinding[] }> = ({ findings }) => {
  const [query, setQuery] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [sourceFilter, setSourceFilter] = useState("all");
  const [verificationFilter, setVerificationFilter] = useState("all");
  const [sortOrder, setSortOrder] = useState<"newest" | "oldest">("newest");

  const sources = useMemo(
    () => Array.from(new Set(findings.map((f) => f.source_name))).sort(),
    [findings]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return findings
      .filter((f) => {
        if (typeFilter !== "all" && f.finding_type !== typeFilter) return false;
        if (sourceFilter !== "all" && f.source_name !== sourceFilter) return false;
        if (verificationFilter !== "all" && f.verification_status !== verificationFilter)
          return false;
        if (!q) return true;
        const hay = [
          f.finding_id,
          f.source_name,
          f.source_reference,
          JSON.stringify(f.data),
        ]
          .join(" ")
          .toLowerCase();
        return hay.includes(q);
      })
      .sort((a, b) => {
        const ta = new Date(a.collected_at).getTime();
        const tb = new Date(b.collected_at).getTime();
        return sortOrder === "newest" ? tb - ta : ta - tb;
      });
  }, [findings, query, typeFilter, sourceFilter, verificationFilter, sortOrder]);

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-semibold text-slate-900">
          Evidence Explorer ({filtered.length} of {findings.length})
        </h2>
      </div>

      <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-5">
        <div className="relative lg:col-span-2">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            aria-label="Search findings"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search finding ID, source, reference, or data..."
            className="w-full rounded-xl border border-slate-200 py-2 pl-9 pr-3 text-xs focus:border-blue-500 focus:outline-none"
          />
        </div>

        <select
          aria-label="Filter by finding type"
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-xs text-slate-700"
        >
          <option value="all">All finding types</option>
          <option value="directly_observed_fact">Directly Observed Fact</option>
          <option value="provider_reported_info">Provider-Reported Info</option>
          <option value="derived_conclusion">Derived Conclusion</option>
          <option value="ai_interpretation">AI Interpretation</option>
        </select>

        <select
          aria-label="Filter by source"
          value={sourceFilter}
          onChange={(e) => setSourceFilter(e.target.value)}
          className="rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-xs text-slate-700"
        >
          <option value="all">All sources</option>
          {sources.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>

        <div className="flex gap-2">
          <select
            aria-label="Filter by verification status"
            value={verificationFilter}
            onChange={(e) => setVerificationFilter(e.target.value)}
            className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-xs text-slate-700"
          >
            <option value="all">All statuses</option>
            <option value="verified">Verified</option>
            <option value="unverified">Unverified</option>
            <option value="partial">Inconclusive</option>
            <option value="disputed">Conflicting</option>
          </select>

          <button
            type="button"
            onClick={() => setSortOrder((o) => (o === "newest" ? "oldest" : "newest"))}
            className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-white px-2.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            title="Sort by collection time"
          >
            <Filter className="h-3.5 w-3.5" />
            {sortOrder === "newest" ? "Newest" : "Oldest"}
          </button>
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          title="No matching findings"
          description="Try clearing or adjusting your finding filters."
        />
      ) : (
        <div className="space-y-3">
          {filtered.map((f) => (
            <FindingCard key={f.finding_id} finding={f} />
          ))}
        </div>
      )}
    </section>
  );
};
