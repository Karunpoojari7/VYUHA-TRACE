import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Brain, Globe, XCircle } from "lucide-react";
import { extractErrorMessage } from "../api/client";
import { osintApi } from "../api/osint";
import type { OsintJobResponse } from "../api/types";
import { Badge } from "../components/common/Badge";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorAlert } from "../components/common/ErrorAlert";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { FindingCard } from "../components/intelligence/FindingCard";

export const OsintPage: React.FC = () => {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [queryType, setQueryType] = useState<"domain" | "username" | "email" | "ip">("domain");
  const [value, setValue] = useState("");
  const [executeSync, setExecuteSync] = useState(true);
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const jobsQ = useQuery({ queryKey: ["osint", "jobs"], queryFn: () => osintApi.listJobs(15) });

  const activeJobQ = useQuery({
    queryKey: ["osint", "job", activeJobId],
    queryFn: () => osintApi.getJob(activeJobId!),
    enabled: Boolean(activeJobId),
    refetchInterval: (query) => {
      const data = query.state.data as OsintJobResponse | undefined;
      if (!data || data.status === "pending" || data.status === "running") return 2000;
      return false;
    },
  });

  const createJobMut = useMutation({
    mutationFn: () =>
      osintApi.createJob({
        query_type: queryType,
        value: value.trim(),
        execute_sync: executeSync,
      }),
    onSuccess: (job) => {
      setActiveJobId(job.job_id);
      qc.invalidateQueries({ queryKey: ["osint", "jobs"] });
    },
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const cancelMut = useMutation({
    mutationFn: (jobId: string) => osintApi.cancelJob(jobId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["osint"] });
    },
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const providerErrors = activeJobQ.data?.provider_errors
    ? Object.entries(activeJobQ.data.provider_errors)
    : [];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-blue-50 p-2.5 text-blue-600">
          <Globe className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">OSINT Intelligence</h1>
          <p className="text-sm text-slate-500">
            Public DNS, RDAP, Certificate Transparency, email, IP, and allowlisted username jobs.
          </p>
        </div>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          setError(null);
          createJobMut.mutate();
        }}
        className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
      >
        <div className="flex flex-col gap-3 sm:flex-row">
          <select
            aria-label="OSINT query type"
            value={queryType}
            onChange={(e) => setQueryType(e.target.value as typeof queryType)}
            className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm font-medium"
          >
            <option value="domain">Domain</option>
            <option value="ip">IP Address</option>
            <option value="email">Email</option>
            <option value="username">Username</option>
          </select>

          <input
            type="text"
            required
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder="example.com, 8.8.8.8, user@example.com, or octocat"
            className="flex-1 rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-blue-500 focus:outline-none"
          />

          <button
            type="submit"
            disabled={createJobMut.isPending}
            className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {createJobMut.isPending ? "Running..." : "Run OSINT Job"}
          </button>
        </div>

        <label className="mt-3 inline-flex items-center gap-2 text-xs text-slate-600">
          <input
            type="checkbox"
            checked={executeSync}
            onChange={(e) => setExecuteSync(e.target.checked)}
            className="rounded border-slate-300 text-blue-600"
          />
          Execute immediately (uncheck to dispatch Celery background job &amp; poll status)
        </label>

        {error && (
          <div className="mt-4">
            <ErrorAlert message={error} onDismiss={() => setError(null)} />
          </div>
        )}
      </form>

      {activeJobQ.data && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div>
              <p className="font-mono text-xs text-slate-500">Job {activeJobQ.data.job_id}</p>
              <p className="mt-0.5 text-sm font-semibold text-slate-900">
                Providers: {activeJobQ.data.selected_providers.join(", ")}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant={activeJobQ.data.status === "completed" ? "verified" : "medium"}>
                {activeJobQ.data.status}
              </Badge>
              {activeJobQ.data.findings.length > 0 && (
                <button
                  type="button"
                  onClick={() =>
                    navigate("/ai", { state: { findings: activeJobQ.data!.findings } })
                  }
                  className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
                >
                  <Brain className="h-3.5 w-3.5" />
                  Analyze with AI
                </button>
              )}
              {(activeJobQ.data.status === "pending" || activeJobQ.data.status === "running") && (
                <button
                  type="button"
                  onClick={() => cancelMut.mutate(activeJobQ.data.job_id)}
                  className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700"
                >
                  <XCircle className="h-3.5 w-3.5" />
                  Cancel
                </button>
              )}
            </div>
          </div>

          {providerErrors.length > 0 && (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
              <div className="flex items-center gap-1.5 font-semibold">
                <AlertTriangle className="h-4 w-4" />
                Partial Provider Warnings / Unavailable Providers
              </div>
              <ul className="mt-1.5 list-disc space-y-1 pl-4">
                {providerErrors.map(([prov, msg]) => (
                  <li key={prov}>
                    <span className="font-semibold">{prov}:</span> {msg}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {activeJobQ.data.findings.map((f) => (
            <FindingCard key={f.finding_id} finding={f} />
          ))}
        </div>
      )}

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-base font-semibold text-slate-900">Recent OSINT Jobs</h2>
        {jobsQ.isLoading ? (
          <LoadingSpinner />
        ) : !jobsQ.data?.length ? (
          <EmptyState title="No OSINT jobs yet" description="Run an OSINT job above to see results." />
        ) : (
          <div className="divide-y divide-slate-100 text-xs">
            {jobsQ.data.map((j) => (
              <button
                key={j.job_id}
                type="button"
                onClick={() => setActiveJobId(j.job_id)}
                className="flex w-full items-center justify-between py-2.5 text-left hover:bg-slate-50"
              >
                <div className="flex items-center gap-2">
                  <Badge variant="indigo">{j.query_type.toUpperCase()}</Badge>
                  <span className="font-mono text-slate-700">{j.job_id}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant={j.status === "completed" ? "verified" : "unverified"}>{j.status}</Badge>
                  <span className="text-slate-500">{j.findings.length} findings</span>
                </div>
              </button>
            ))}
          </div>
        )}
      </section>
    </div>
  );
};
