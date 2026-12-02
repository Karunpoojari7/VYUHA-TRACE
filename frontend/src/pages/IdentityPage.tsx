import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Brain, Fingerprint, Info } from "lucide-react";
import { extractErrorMessage } from "../api/client";
import { identityApi } from "../api/identity";
import type { IdentityResponse } from "../api/types";
import { Badge } from "../components/common/Badge";
import { ErrorAlert } from "../components/common/ErrorAlert";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { FindingCard } from "../components/intelligence/FindingCard";

type TabKey = "phone" | "email" | "username" | "ip" | "imei";

const TABS: Array<{ key: TabKey; label: string; placeholder: string }> = [
  { key: "phone", label: "Phone", placeholder: "+919876543210" },
  { key: "email", label: "Email", placeholder: "analyst@example.com" },
  { key: "username", label: "Username", placeholder: "octocat" },
  { key: "ip", label: "IP Address", placeholder: "8.8.8.8" },
  { key: "imei", label: "IMEI", placeholder: "356938035643809" },
];

export const IdentityPage: React.FC = () => {
  const navigate = useNavigate();
  const [tab, setTab] = useState<TabKey>("phone");
  const [value, setValue] = useState("");
  const [defaultRegion, setDefaultRegion] = useState("IN");
  const [checkDns, setCheckDns] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<IdentityResponse | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      let res: IdentityResponse;
      if (tab === "phone") res = await identityApi.phone(value.trim(), defaultRegion);
      else if (tab === "email") res = await identityApi.email(value.trim(), checkDns);
      else if (tab === "username") res = await identityApi.username(value.trim());
      else if (tab === "ip") res = await identityApi.ip(value.trim());
      else res = await identityApi.imei(value.trim());
      setResult(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const activeTab = TABS.find((t) => t.key === tab)!;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-blue-50 p-2.5 text-blue-600">
          <Fingerprint className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Identity Intelligence</h1>
          <p className="text-sm text-slate-500">
            Validate and inspect public metadata for digital identifiers. Phone and IMEI lookups
            never reveal subscriber identities or GPS location.
          </p>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={() => {
              setTab(t.key);
              setResult(null);
              setError(null);
            }}
            className={`rounded-xl px-4 py-2 text-sm font-medium transition ${
              tab === t.key
                ? "bg-blue-600 text-white"
                : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <form
        onSubmit={handleSubmit}
        className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
      >
        <div className="flex flex-col gap-3 sm:flex-row">
          {tab === "phone" && (
            <select
              aria-label="Default phone region"
              value={defaultRegion}
              onChange={(e) => setDefaultRegion(e.target.value)}
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm font-medium text-slate-700"
            >
              <option value="IN">IN (+91)</option>
              <option value="US">US (+1)</option>
              <option value="GB">GB (+44)</option>
              <option value="SG">SG (+65)</option>
              <option value="AU">AU (+61)</option>
            </select>
          )}
          <input
            type="text"
            required
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder={activeTab.placeholder}
            className="flex-1 rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
          />
          <button
            type="submit"
            disabled={loading}
            className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {loading ? "Analyzing..." : `Analyze ${activeTab.label}`}
          </button>
        </div>

        {tab === "email" && (
          <label className="mt-3 inline-flex items-center gap-2 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={checkDns}
              onChange={(e) => setCheckDns(e.target.checked)}
              className="rounded border-slate-300 text-blue-600"
            />
            Inspect public domain DNS (MX / SPF / DMARC)
          </label>
        )}

        {error && (
          <div className="mt-4">
            <ErrorAlert message={error} onDismiss={() => setError(null)} />
          </div>
        )}
      </form>

      {loading && <LoadingSpinner label="Running identity analysis..." />}

      {result && !loading && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div>
              <p className="text-xs text-slate-500">Normalized {result.identifier_type.toUpperCase()}</p>
              <p className="font-mono text-base font-semibold text-slate-900">
                {result.normalized_value}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant={result.is_valid ? "verified" : "low"}>
                {result.is_valid ? "Valid Format" : "Invalid"}
              </Badge>
              {result.findings.length > 0 && (
                <button
                  type="button"
                  onClick={() => navigate("/ai", { state: { findings: result.findings } })}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
                >
                  <Brain className="h-3.5 w-3.5" />
                  Analyze with AI
                </button>
              )}
            </div>
          </div>

          {result.limitations.length > 0 && (
            <div className="flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-600">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
              <ul className="list-disc pl-4">
                {result.limitations.map((lim, i) => (
                  <li key={i}>{lim}</li>
                ))}
              </ul>
            </div>
          )}

          {result.findings.map((f) => (
            <FindingCard key={f.finding_id} finding={f} />
          ))}
        </div>
      )}
    </div>
  );
};
