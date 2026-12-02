import React, { useState } from "react";
import { Check, ChevronDown, ChevronRight, Copy, ExternalLink, Info } from "lucide-react";
import type { IntelligenceFinding } from "../../api/types";
import { isSafeHttpUrl } from "../../utils/validators";
import {
  Badge,
  confidenceVariant,
  formatConfidenceLabel,
  formatVerificationLabel,
  verificationVariant,
} from "../common/Badge";

const FINDING_TYPE_LABEL: Record<string, string> = {
  directly_observed_fact: "Directly Observed Fact",
  provider_reported_info: "Provider-Reported Info",
  derived_conclusion: "Derived Conclusion",
  ai_interpretation: "AI Interpretation (Unverified Evidence)",
};

export const FindingCard: React.FC<{ finding: IntelligenceFinding }> = ({ finding }) => {
  const [expanded, setExpanded] = useState(false);
  const [copied, setCopied] = useState(false);
  const safeLink = isSafeHttpUrl(finding.source_reference);

  // Never present an AI-generated interpretation as verified evidence
  const effectiveVerification =
    finding.finding_type === "ai_interpretation" && finding.verification_status === "verified"
      ? "unverified"
      : finding.verification_status;

  const handleCopyRef = async () => {
    try {
      await navigator.clipboard.writeText(finding.source_reference);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // Clipboard unavailable in non-secure/test context
    }
  };

  return (
    <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-slate-300">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm font-semibold text-slate-900">{finding.source_name}</span>
            <Badge variant="indigo">
              {FINDING_TYPE_LABEL[finding.finding_type] ?? finding.finding_type}
            </Badge>
          </div>
          <p className="mt-0.5 font-mono text-[11px] text-slate-400">
            Finding ID: {finding.finding_id}
          </p>
          <div className="mt-1 flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
            <span className="font-mono break-all">{finding.source_reference}</span>
            <button
              type="button"
              onClick={handleCopyRef}
              className="inline-flex items-center gap-1 rounded border border-slate-200 px-1.5 py-0.5 text-[11px] text-slate-600 hover:bg-slate-50"
              aria-label="Copy source reference"
            >
              {copied ? <Check className="h-3 w-3 text-emerald-600" /> : <Copy className="h-3 w-3" />}
              {copied ? "Copied" : "Copy"}
            </button>
            {safeLink && (
              <a
                href={finding.source_reference}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-0.5 text-blue-600 hover:text-blue-800"
                aria-label="Open external source reference"
              >
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={confidenceVariant(finding.confidence_level)}>
            {formatConfidenceLabel(finding.confidence_level)}
          </Badge>
          <Badge variant={verificationVariant(effectiveVerification)}>
            {formatVerificationLabel(effectiveVerification)}
          </Badge>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-500">
        <span>Collected: {new Date(finding.collected_at).toLocaleString()}</span>
        <span>
          Observed: {finding.observed_at ? new Date(finding.observed_at).toLocaleString() : "Not recorded"}
        </span>
      </div>

      {finding.limitations.length > 0 && (
        <div className="mt-3 flex items-start gap-2 rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600">
          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
          <ul className="list-disc pl-3">
            {finding.limitations.map((lim, i) => (
              <li key={i}>{lim}</li>
            ))}
          </ul>
        </div>
      )}

      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:text-blue-800"
      >
        {expanded ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
        {expanded ? "Hide collected evidence" : "Inspect collected evidence"}
      </button>

      {expanded && (
        <pre className="mt-2 max-h-80 overflow-auto rounded-lg border border-slate-200 bg-slate-950 p-3 font-mono text-xs text-slate-100">
          {JSON.stringify(finding.data, null, 2)}
        </pre>
      )}
    </article>
  );
};
