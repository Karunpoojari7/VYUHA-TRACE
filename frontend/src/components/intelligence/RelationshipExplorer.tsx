import React, { useMemo } from "react";
import { GitBranch, Info } from "lucide-react";
import type { IntelligenceFinding } from "../../api/types";
import { Badge, formatVerificationLabel, verificationVariant } from "../common/Badge";
import { EmptyState } from "../common/EmptyState";

export interface ExtractedRelationship {
  entityType: "email" | "domain" | "ip" | "username";
  entityValue: string;
  relation: string;
  findingId: string;
  sourceName: string;
  sourceReference: string;
  verificationStatus: string;
}

const EMAIL_RE = /\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b/g;
const IPV4_RE = /\b(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\b/g;
const DOMAIN_RE = /\b(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}\b/g;

export function extractRelationshipsFromFindings(
  findings: IntelligenceFinding[]
): ExtractedRelationship[] {
  const results: ExtractedRelationship[] = [];
  const seen = new Set<string>();

  const pushUnique = (rel: ExtractedRelationship) => {
    const key = `${rel.entityType}:${rel.entityValue}:${rel.findingId}`;
    if (seen.has(key)) return;
    seen.add(key);
    results.push(rel);
  };

  for (const f of findings) {
    const serialized = JSON.stringify(f.data);

    for (const m of serialized.match(EMAIL_RE) ?? []) {
      pushUnique({
        entityType: "email",
        entityValue: m.toLowerCase(),
        relation: "Observed email identifier",
        findingId: f.finding_id,
        sourceName: f.source_name,
        sourceReference: f.source_reference,
        verificationStatus: f.verification_status,
      });
    }

    for (const m of serialized.match(IPV4_RE) ?? []) {
      pushUnique({
        entityType: "ip",
        entityValue: m,
        relation: "Observed IPv4 address",
        findingId: f.finding_id,
        sourceName: f.source_name,
        sourceReference: f.source_reference,
        verificationStatus: f.verification_status,
      });
    }

    for (const m of serialized.match(DOMAIN_RE) ?? []) {
      const lower = m.toLowerCase();
      if (lower.endsWith(".json") || lower.endsWith(".com.") || lower.includes("..")) continue;
      pushUnique({
        entityType: "domain",
        entityValue: lower,
        relation: "Observed domain / host",
        findingId: f.finding_id,
        sourceName: f.source_name,
        sourceReference: f.source_reference,
        verificationStatus: f.verification_status,
      });
    }

    if (typeof f.data.username === "string" && f.data.username.trim()) {
      pushUnique({
        entityType: "username",
        entityValue: f.data.username.trim(),
        relation: `Public handle on ${String(f.data.platform ?? f.source_name)}`,
        findingId: f.finding_id,
        sourceName: f.source_name,
        sourceReference: f.source_reference,
        verificationStatus: f.verification_status,
      });
    }
  }

  return results;
}

export const RelationshipExplorer: React.FC<{ findings: IntelligenceFinding[] }> = ({ findings }) => {
  const relationships = useMemo(() => extractRelationshipsFromFindings(findings), [findings]);

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <GitBranch className="h-4 w-4 text-indigo-600" />
          <h2 className="text-base font-semibold text-slate-900">
            Relationship Explorer ({relationships.length})
          </h2>
        </div>
      </div>

      <div className="flex items-start gap-2 rounded-xl bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600">
        <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
        <span>
          Only entities explicitly present in collected findings are shown. Co-occurrence does not
          imply ownership, identity, or personal relationships.
        </span>
      </div>

      {relationships.length === 0 ? (
        <EmptyState
          title="No entity relationships extracted"
          description="No emails, domains, IPs, or usernames were observed in the collected findings."
        />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2">
          {relationships.map((r) => (
            <div
              key={`${r.entityType}:${r.entityValue}:${r.findingId}`}
              className="rounded-xl border border-slate-200 p-3.5 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <Badge variant="indigo">{r.entityType.toUpperCase()}</Badge>
                <Badge variant={verificationVariant(r.verificationStatus)}>
                  {formatVerificationLabel(r.verificationStatus)}
                </Badge>
              </div>
              <p className="mt-2 font-mono text-sm font-semibold text-slate-900 break-all">
                {r.entityValue}
              </p>
              <p className="mt-1 text-slate-600">{r.relation}</p>
              <p className="mt-2 font-mono text-[11px] text-slate-400 break-all">
                Source: {r.sourceName} • Finding {r.findingId}
              </p>
            </div>
          ))}
        </div>
      )}
    </section>
  );
};
