import React, { useState } from "react";
import { useLocation } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Brain,
  CheckCircle2,
  Download,
  FileText,
  HelpCircle,
  MessageSquare,
} from "lucide-react";
import { aiApi } from "../api/ai";
import { extractErrorMessage } from "../api/client";
import { investigateApi } from "../api/investigate";
import type { AIAnalysisResult, AIAskResponse, IntelligenceFinding } from "../api/types";
import { Badge, confidenceVariant } from "../components/common/Badge";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorAlert } from "../components/common/ErrorAlert";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { downloadJson } from "../utils/exportReport";

const QUICK_QUESTIONS = [
  "Summarize the important findings.",
  "Are there contradictions?",
  "What remains unverified?",
  "Explain the investigation timeline.",
];

export const AiPage: React.FC = () => {
  const location = useLocation();
  const initialFindings = (
    location.state as { findings?: IntelligenceFinding[] } | null
  )?.findings;

  const qc = useQueryClient();
  const [selectedInvId, setSelectedInvId] = useState("");
  const [question, setQuestion] = useState("");
  const [qaResult, setQaResult] = useState<AIAskResponse | null>(null);

  const [title, setTitle] = useState("VYUHA TRACE Intelligence Report");
  const [findingsJson, setFindingsJson] = useState(
    initialFindings ? JSON.stringify(initialFindings, null, 2) : "[]"
  );
  const [analysis, setAnalysis] = useState<AIAnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const statusQ = useQuery({ queryKey: ["ai", "status"], queryFn: aiApi.getStatus });
  const investigationsQ = useQuery({
    queryKey: ["investigations", "ai-selector"],
    queryFn: () => investigateApi.list(25),
  });
  const reportsQ = useQuery({ queryKey: ["ai", "reports"], queryFn: () => aiApi.listReports(15) });

  const parseFindings = (): IntelligenceFinding[] => {
    const parsed = JSON.parse(findingsJson);
    if (!Array.isArray(parsed)) throw new Error("Findings JSON must be an array.");
    return parsed as IntelligenceFinding[];
  };

  const askMut = useMutation({
    mutationFn: (qText: string) =>
      aiApi.ask({
        investigation_id: selectedInvId || null,
        question: qText.trim(),
        findings: selectedInvId ? [] : parseFindings(),
      }),
    onSuccess: setQaResult,
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const analyzeMut = useMutation({
    mutationFn: () => aiApi.analyze({ findings: parseFindings() }),
    onSuccess: setAnalysis,
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const reportMut = useMutation({
    mutationFn: () => aiApi.generateReport({ title: title.trim(), findings: parseFindings() }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["ai", "reports"] }),
    onError: (e) => setError(extractErrorMessage(e)),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-600">
            <Brain className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">AI Intelligence</h1>
            <p className="text-sm text-slate-500">
              Evidence-grounded Q&amp;A, quality assessment, contradiction checks, and report generation.
            </p>
          </div>
        </div>

        {statusQ.data && (
          <Badge variant={statusQ.data.available ? "verified" : "medium"}>
            {statusQ.data.available
              ? `Ollama Ready (${statusQ.data.configured_model})`
              : "Ollama Offline — Deterministic Fallback Active"}
          </Badge>
        )}
      </div>

      {error && <ErrorAlert message={error} onDismiss={() => setError(null)} />}

      {/* Natural-Language Investigation Q&A */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex items-center gap-2">
          <MessageSquare className="h-4 w-4 text-blue-600" />
          <h2 className="text-base font-semibold text-slate-900">
            Natural-Language Evidence Q&amp;A
          </h2>
        </div>

        <div className="grid gap-3 sm:grid-cols-3">
          <select
            aria-label="Select investigation"
            value={selectedInvId}
            onChange={(e) => setSelectedInvId(e.target.value)}
            className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-700"
          >
            <option value="">Use pasted findings JSON below</option>
            {investigationsQ.data?.map((inv) => (
              <option key={inv.investigation_id} value={inv.investigation_id}>
                {inv.input_type.toUpperCase()} • {inv.investigation_id.slice(0, 8)} ({inv.status})
              </option>
            ))}
          </select>

          <input
            type="text"
            aria-label="Ask a question about collected evidence"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question grounded in your investigation findings..."
            className="sm:col-span-2 rounded-xl border border-slate-200 px-3.5 py-2 text-sm focus:border-blue-500 focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-1.5">
            {QUICK_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => {
                  setQuestion(q);
                  setError(null);
                  askMut.mutate(q);
                }}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] text-slate-700 hover:bg-slate-100"
              >
                <HelpCircle className="h-3 w-3 text-slate-400" />
                {q}
              </button>
            ))}
          </div>

          <button
            type="button"
            disabled={!question.trim() || askMut.isPending}
            onClick={() => {
              setError(null);
              askMut.mutate(question);
            }}
            className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {askMut.isPending ? "Answering..." : "Ask AI"}
          </button>
        </div>

        {qaResult && (
          <div className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-4 space-y-3 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold text-slate-900">
                Evidence-Grounded Answer ({qaResult.evidence_quality.assessment_label})
              </span>
              <Badge variant={qaResult.ollama_used ? "verified" : "medium"}>
                {qaResult.ollama_used ? `Ollama: ${qaResult.model_name}` : "Deterministic Fallback"}
              </Badge>
            </div>
            <p className="text-sm text-slate-800">{qaResult.answer}</p>

            {qaResult.cited_finding_ids.length > 0 && (
              <p className="font-mono text-[11px] text-slate-600">
                Cited Findings: {qaResult.cited_finding_ids.join(", ")}
              </p>
            )}

            {qaResult.unverified_hypotheses.length > 0 && (
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-amber-900">
                <p className="font-semibold">Unverified AI Hypotheses (Not Evidence):</p>
                <ul className="mt-1 list-disc pl-4">
                  {qaResult.unverified_hypotheses.map((h, i) => (
                    <li key={i}>{h}</li>
                  ))}
                </ul>
              </div>
            )}

            {qaResult.evidence_quality.factors.length > 0 && (
              <ul className="list-disc pl-4 text-slate-600">
                {qaResult.evidence_quality.factors.map((f, i) => (
                  <li key={i}>{f}</li>
                ))}
              </ul>
            )}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div>
          <label className="block text-xs font-medium text-slate-700">Report Title</label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-200 px-3.5 py-2 text-sm"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-700">
            Findings JSON Array (populated automatically when sent from Identity/OSINT, or paste manually)
          </label>
          <textarea
            rows={5}
            value={findingsJson}
            onChange={(e) => setFindingsJson(e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 p-3 font-mono text-xs"
          />
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() => {
              setError(null);
              analyzeMut.mutate();
            }}
            disabled={analyzeMut.isPending}
            className="rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            {analyzeMut.isPending ? "Analyzing..." : "Analyze Findings"}
          </button>
          <button
            type="button"
            onClick={() => {
              setError(null);
              reportMut.mutate();
            }}
            disabled={reportMut.isPending}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            <FileText className="h-4 w-4" />
            {reportMut.isPending ? "Generating..." : "Generate & Save Report"}
          </button>
        </div>
      </section>

      {analysis && (
        <section className="rounded-2xl border border-indigo-200 bg-indigo-50/40 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-slate-900">AI Analysis Result</h2>
            <div className="flex items-center gap-2">
              <Badge variant={confidenceVariant(analysis.confidence)}>{analysis.confidence}</Badge>
              <Badge variant={analysis.ollama_used ? "verified" : "medium"}>
                {analysis.ollama_used ? `Ollama: ${analysis.model_name}` : "Deterministic Fallback"}
              </Badge>
            </div>
          </div>
          <p className="text-sm text-slate-800">{analysis.summary}</p>
          <p className="text-xs text-slate-600">{analysis.confidence_explanation}</p>

          <div className="grid gap-4 md:grid-cols-2 text-xs">
            <div className="rounded-xl border border-slate-200 bg-white p-3.5">
              <h3 className="flex items-center gap-1.5 font-semibold text-slate-900">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                Evidence-Backed Claims ({analysis.supported_claims.length})
              </h3>
              {analysis.supported_claims.length === 0 ? (
                <p className="mt-1.5 text-slate-500">None.</p>
              ) : (
                <ul className="mt-1.5 list-disc space-y-1 pl-4 text-slate-700">
                  {analysis.supported_claims.map((c, i) => (
                    <li key={i}>
                      {c.statement} <span className="font-mono text-[10px] text-slate-400">({c.evidence_finding_ids.join(", ")})</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-3.5">
              <h3 className="flex items-center gap-1.5 font-semibold text-slate-900">
                <AlertTriangle className="h-4 w-4 text-amber-600" />
                Conflicts &amp; Rejected Claims
              </h3>
              {analysis.conflicts_detected.length === 0 && analysis.rejected_claims.length === 0 ? (
                <p className="mt-1.5 text-slate-500">No conflicts or rejected claims.</p>
              ) : (
                <ul className="mt-1.5 list-disc space-y-1 pl-4 text-amber-800">
                  {analysis.conflicts_detected.map((c, i) => (
                    <li key={`c-${i}`}>{c}</li>
                  ))}
                  {analysis.rejected_claims.map((r, i) => (
                    <li key={`r-${i}`}>{r}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {analysis.limitations.length > 0 && (
            <ul className="list-disc pl-5 text-xs text-slate-600">
              {analysis.limitations.map((l, i) => (
                <li key={i}>{l}</li>
              ))}
            </ul>
          )}
        </section>
      )}

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-base font-semibold text-slate-900">Saved AI Reports</h2>
        {reportsQ.isLoading ? (
          <LoadingSpinner />
        ) : !reportsQ.data?.length ? (
          <EmptyState title="No AI reports saved" description="Generate a report above to persist it." />
        ) : (
          <div className="divide-y divide-slate-100 text-xs">
            {reportsQ.data.map((r) => (
              <div key={r.report_id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="font-semibold text-slate-900">{r.title}</p>
                  <p className="text-slate-500">
                    {new Date(r.generated_at).toLocaleString()} • Model: {r.model_name}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant={confidenceVariant(r.confidence)}>{r.confidence}</Badge>
                  <button
                    type="button"
                    onClick={() => downloadJson(`vyuha-report-${r.report_id}.json`, r)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <Download className="h-3.5 w-3.5" />
                    JSON
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
};
