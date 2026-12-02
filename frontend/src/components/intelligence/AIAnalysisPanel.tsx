import React from "react";
import { AlertTriangle, Brain, CheckCircle2, Info } from "lucide-react";
import type { IntelligenceFinding, InvestigateResponse } from "../../api/types";
import { Badge, confidenceVariant, formatConfidenceLabel } from "../common/Badge";

export const AIAnalysisPanel: React.FC<{
  aiAnalysis: InvestigateResponse["ai_analysis"];
  findings: IntelligenceFinding[];
}> = ({ aiAnalysis, findings }) => {
  const hasSummary = Boolean(aiAnalysis.summary && aiAnalysis.summary.trim());
  const importantFindings = findings.filter(
    (f) => f.confidence_level === "VERIFIED" || f.confidence_level === "HIGH"
  );
  const contradictions = aiAnalysis.conflicts_detected ?? [];

  return (
    <section className="rounded-2xl border border-indigo-200 bg-indigo-50/40 p-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Brain className="h-5 w-5 text-indigo-600" />
          <h2 className="text-base font-semibold text-slate-900">
            AI Analysis Panel (Secondary Interpretation — Not Primary Evidence)
          </h2>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={confidenceVariant(aiAnalysis.confidence)}>
            Confidence: {formatConfidenceLabel(aiAnalysis.confidence)}
          </Badge>
          {aiAnalysis.ollama_used === false && (
            <Badge variant="medium">Ollama Unavailable — Deterministic Fallback</Badge>
          )}
        </div>
      </div>

      {!hasSummary ? (
        <div className="flex items-start gap-2 rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-600">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
          <span>
            AI synthesis was not generated or AI service is currently unavailable. Original
            collected findings below remain unaffected.
          </span>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="rounded-xl border border-indigo-100 bg-white p-4">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Executive Summary
            </h3>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-800">{aiAnalysis.summary}</p>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-4 text-xs">
              <h3 className="flex items-center gap-1.5 font-semibold text-slate-900">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                High-Confidence Evidence ({importantFindings.length})
              </h3>
              {importantFindings.length === 0 ? (
                <p className="mt-2 text-slate-500">No high-confidence primary findings observed.</p>
              ) : (
                <ul className="mt-2 list-disc space-y-1 pl-4 text-slate-700">
                  {importantFindings.slice(0, 5).map((f) => (
                    <li key={f.finding_id}>
                      <span className="font-medium">{f.source_name}</span> ({f.confidence_level}) —{" "}
                      <span className="font-mono text-[11px]">{f.source_reference}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-4 text-xs">
              <h3 className="flex items-center gap-1.5 font-semibold text-slate-900">
                <AlertTriangle className="h-4 w-4 text-amber-600" />
                Contradictions &amp; Conflicts ({contradictions.length})
              </h3>
              {contradictions.length === 0 ? (
                <p className="mt-2 text-slate-500">No contradictory findings detected.</p>
              ) : (
                <ul className="mt-2 list-disc space-y-1 pl-4 text-amber-800">
                  {contradictions.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {aiAnalysis.limitations.length > 0 && (
            <div className="rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-600">
              <h3 className="font-semibold text-slate-900">Evidence Limitations</h3>
              <ul className="mt-1.5 list-disc space-y-1 pl-4">
                {aiAnalysis.limitations.map((lim, i) => (
                  <li key={i}>{lim}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-600">
            <h3 className="font-semibold text-slate-900">Recommended Verification Steps</h3>
            <ul className="mt-1.5 list-disc space-y-1 pl-4">
              <li>Cross-check unverified or inconclusive observations against primary records.</li>
              <li>Do not treat approximate IP geolocation or AI summaries as exact GPS location.</li>
            </ul>
          </div>
        </div>
      )}
    </section>
  );
};
