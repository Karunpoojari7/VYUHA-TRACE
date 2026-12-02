import React from "react";
import { useLocation, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FileDown, FileText, MapPin, ShieldCheck, XCircle } from "lucide-react";
import { investigateApi } from "../api/investigate";
import type { IntelligenceFinding, InvestigateResponse } from "../api/types";
import { Badge, confidenceVariant, formatConfidenceLabel } from "../components/common/Badge";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorAlert } from "../components/common/ErrorAlert";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { AIAnalysisPanel } from "../components/intelligence/AIAnalysisPanel";
import { EvidenceExplorer } from "../components/intelligence/EvidenceExplorer";
import { IntelligenceMap } from "../components/intelligence/IntelligenceMap";
import { InvestigationTimeline } from "../components/intelligence/InvestigationTimeline";
import { RelationshipExplorer } from "../components/intelligence/RelationshipExplorer";
import { extractGeoPointsFromInvestigation } from "../utils/geospatial";
import {
  downloadJson,
  exportInvestigationMarkdown,
  exportInvestigationPdf,
} from "../utils/exportReport";

export const InvestigationResultsPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const location = useLocation();
  const qc = useQueryClient();
  const initialData = (location.state as { investigation?: InvestigateResponse } | null)
    ?.investigation;

  const { data, isLoading, error } = useQuery({
    queryKey: ["investigation", id],
    queryFn: () => investigateApi.get(id!),
    enabled: Boolean(id),
    initialData,
    refetchInterval: (query) => {
      const st = (query.state.data as InvestigateResponse | undefined)?.status;
      if (st === "pending" || st === "queued" || st === "running") return 2000;
      return false;
    },
  });

  const cancelMut = useMutation({
    mutationFn: () => investigateApi.cancel(id!),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["investigation", id] }),
  });

  if (isLoading) return <LoadingSpinner label="Loading investigation results..." />;
  if (error) return <ErrorAlert message="Unable to load investigation results." />;
  if (!data) return <EmptyState title="Investigation not found" description="No data available." />;

  const identityFindings =
    (data.identity?.findings as IntelligenceFinding[] | undefined) ?? [];
  const allFindings = [
    ...identityFindings,
    ...(data.osint?.findings ?? []),
    ...(data.correlations ?? []),
  ];

  const verifiedCount = allFindings.filter((f) => f.verification_status === "verified").length;
  const unverifiedCount = allFindings.filter((f) => f.verification_status === "unverified").length;
  const inconclusiveCount = allFindings.filter((f) => f.verification_status === "partial").length;
  const conflictingCount = allFindings.filter((f) => f.verification_status === "disputed").length;

  const isInProgress =
    data.status === "pending" || data.status === "queued" || data.status === "running";
  const serviceStatuses = Object.entries(data.service_statuses ?? {});
  const geoPoints = extractGeoPointsFromInvestigation(data, allFindings);

  return (
    <div className="space-y-8">
      {/* Investigation Overview */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge
                variant={
                  data.status === "completed"
                    ? "verified"
                    : data.status === "failed"
                      ? "conflicting"
                      : "medium"
                }
              >
                {data.status}
              </Badge>
              {data.input_type && (
                <Badge variant="indigo">{data.input_type.toUpperCase()}</Badge>
              )}
              <Badge variant={confidenceVariant(data.ai_analysis.confidence)}>
                AI: {formatConfidenceLabel(data.ai_analysis.confidence)}
              </Badge>
            </div>
            <h1 className="mt-2 text-2xl font-bold text-slate-900">Investigation Overview</h1>
            <p className="font-mono text-xs text-slate-500">ID: {data.investigation_id}</p>
          </div>

          <div className="flex flex-wrap gap-2">
            {isInProgress && (
              <button
                type="button"
                onClick={() => cancelMut.mutate()}
                disabled={cancelMut.isPending}
                className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100"
              >
                <XCircle className="h-3.5 w-3.5" />
                Cancel Investigation
              </button>
            )}
            <button
              type="button"
              onClick={() =>
                downloadJson(`vyuha-investigation-${data.investigation_id}.json`, data)
              }
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Download className="h-3.5 w-3.5" />
              Export JSON
            </button>
            <button
              type="button"
              onClick={() => exportInvestigationMarkdown(data)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <FileText className="h-3.5 w-3.5" />
              Export Markdown
            </button>
            <button
              type="button"
              onClick={() => exportInvestigationPdf(data)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              <FileDown className="h-3.5 w-3.5" />
              Export PDF
            </button>
          </div>
        </div>

        {isInProgress && (
          <LoadingSpinner label={`Investigation is ${data.status}... polling for updates`} />
        )}

        {serviceStatuses.length > 0 && (
          <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-3">
            {serviceStatuses.map(([svc, info]) => (
              <Badge
                key={svc}
                variant={
                  info.status === "completed"
                    ? "verified"
                    : info.status === "failed"
                      ? "conflicting"
                      : "neutral"
                }
              >
                {svc}: {info.status}
              </Badge>
            ))}
          </div>
        )}

        <dl className="grid gap-4 border-t border-slate-100 pt-4 text-xs sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <dt className="text-slate-500">Created</dt>
            <dd className="mt-0.5 font-medium text-slate-900">
              {data.created_at ? new Date(data.created_at).toLocaleString() : "Not recorded"}
            </dd>
          </div>
          <div>
            <dt className="text-slate-500">Last Updated / Completed</dt>
            <dd className="mt-0.5 font-medium text-slate-900">
              {data.completed_at ? new Date(data.completed_at).toLocaleString() : "In progress"}
            </dd>
          </div>
          <div>
            <dt className="text-slate-500">Enabled Services</dt>
            <dd className="mt-0.5 font-medium text-slate-900">
              {data.enabled_services && data.enabled_services.length > 0
                ? data.enabled_services.join(", ")
                : "identity, osint, location, ai"}
            </dd>
          </div>
          <div>
            <dt className="text-slate-500">Verification Summary ({allFindings.length} findings)</dt>
            <dd className="mt-1 flex flex-wrap gap-1.5">
              <Badge variant="verified">{verifiedCount} Verified</Badge>
              <Badge variant="unverified">{unverifiedCount} Unverified</Badge>
              {inconclusiveCount > 0 && (
                <Badge variant="inconclusive">{inconclusiveCount} Inconclusive</Badge>
              )}
              {conflictingCount > 0 && (
                <Badge variant="conflicting">{conflictingCount} Conflicting</Badge>
              )}
            </dd>
          </div>
        </dl>
      </section>

      {/* AI Analysis Panel */}
      <AIAnalysisPanel aiAnalysis={data.ai_analysis} findings={allFindings} />

      {/* Location Assessment */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-3 flex items-center gap-2">
          <MapPin className="h-4 w-4 text-blue-600" />
          <h2 className="text-base font-semibold text-slate-900">Location Assessment</h2>
          <ShieldCheck className="h-4 w-4 text-emerald-600" />
        </div>
        <pre className="overflow-auto rounded-xl bg-slate-50 p-3 font-mono text-xs text-slate-700">
          {JSON.stringify(data.location, null, 2)}
        </pre>
      </section>

      {/* Investigation Map */}
      <IntelligenceMap
        points={geoPoints}
        title="Investigation Geospatial Map"
        onSelectFinding={() => {
          document.getElementById("evidence-explorer")?.scrollIntoView({ behavior: "smooth" });
        }}
      />

      {/* Relationship Explorer */}
      <RelationshipExplorer findings={allFindings} />

      {/* Evidence Explorer */}
      <div id="evidence-explorer">
        <EvidenceExplorer findings={allFindings} />
      </div>

      {/* Investigation Timeline */}
      <InvestigationTimeline
        findings={allFindings}
        createdAt={data.created_at}
        completedAt={data.completed_at}
      />
    </div>
  );
};
