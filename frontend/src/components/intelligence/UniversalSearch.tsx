import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, ShieldCheck, Sparkles } from "lucide-react";
import { extractErrorMessage } from "../../api/client";
import { investigateApi } from "../../api/investigate";
import type { InvestigateInputType, InvestigateServiceType } from "../../api/types";
import { applicableServicesForType, detectInputType } from "../../utils/validators";
import { ErrorAlert } from "../common/ErrorAlert";

const INPUT_TYPES: Array<{ value: InvestigateInputType | "auto"; label: string }> = [
  { value: "auto", label: "Auto-detect" },
  { value: "email", label: "Email" },
  { value: "domain", label: "Domain" },
  { value: "ip", label: "IP Address" },
  { value: "username", label: "Username" },
  { value: "phone", label: "Phone" },
  { value: "imei", label: "IMEI" },
];

const ALL_SERVICES: Array<{ id: InvestigateServiceType; label: string }> = [
  { id: "identity", label: "Identity" },
  { id: "osint", label: "OSINT" },
  { id: "location", label: "Location" },
  { id: "ai", label: "AI" },
];

export const UniversalSearch: React.FC = () => {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [selectedType, setSelectedType] = useState<InvestigateInputType | "auto">("auto");
  const [services, setServices] = useState<InvestigateServiceType[]>(["identity", "osint", "ai"]);
  const [includePublic, setIncludePublic] = useState(true);
  const [includeAuthLocation, setIncludeAuthLocation] = useState(false);
  const [generateAi, setGenerateAi] = useState(true);
  const [executeSync, setExecuteSync] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const effectiveType: InvestigateInputType =
    selectedType === "auto" ? detectInputType(query || "") : selectedType;

  useEffect(() => {
    setServices(applicableServicesForType(effectiveType));
  }, [effectiveType]);

  const toggleService = (svc: InvestigateServiceType) => {
    setServices((prev) =>
      prev.includes(svc) ? prev.filter((s) => s !== svc) : [...prev, svc]
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setError("Please enter a valid identifier (at least 2 characters).");
      return;
    }
    if (services.length === 0) {
      setError("Please select at least one intelligence service.");
      return;
    }

    setError(null);
    setSubmitting(true);
    try {
      const res = await investigateApi.run({
        input_type: effectiveType,
        value: trimmed,
        services,
        options: {
          include_public_sources: includePublic,
          include_authorized_location: includeAuthLocation,
          generate_ai_report: generateAi,
        },
        execute_sync: executeSync,
      });
      navigate(`/investigations/${res.investigation_id}`, { state: { investigation: res } });
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 space-y-4"
    >
      <div className="flex flex-col gap-3 sm:flex-row">
        <select
          aria-label="Identifier type"
          value={selectedType}
          onChange={(e) => setSelectedType(e.target.value as InvestigateInputType | "auto")}
          className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm font-medium text-slate-700 focus:border-blue-500 focus:outline-none"
        >
          {INPUT_TYPES.map((t) => (
            <option key={t.value} value={t.value}>
              {t.label}
            </option>
          ))}
        </select>

        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Enter email, domain, IP, username, phone (+91...), or 15-digit IMEI"
            className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-4 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
          />
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:opacity-60"
        >
          <Sparkles className="h-4 w-4" />
          {submitting ? "Investigating..." : "Investigate"}
        </button>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3 text-xs text-slate-600">
        <div className="flex flex-wrap items-center gap-3">
          <span className="font-semibold text-slate-700">Services:</span>
          {ALL_SERVICES.map((svc) => (
            <label key={svc.id} className="inline-flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={services.includes(svc.id)}
                onChange={() => toggleService(svc.id)}
                className="rounded border-slate-300 text-blue-600"
              />
              {svc.label}
            </label>
          ))}
        </div>

        {query.trim() && (
          <span className="font-medium text-indigo-600">
            Target type: <span className="uppercase">{effectiveType}</span>
          </span>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-4 text-xs text-slate-600">
        <label className="inline-flex items-center gap-1.5">
          <input
            type="checkbox"
            checked={includePublic}
            onChange={(e) => setIncludePublic(e.target.checked)}
            className="rounded border-slate-300 text-blue-600"
          />
          Public OSINT sources
        </label>
        <label className="inline-flex items-center gap-1.5">
          <input
            type="checkbox"
            checked={includeAuthLocation}
            onChange={(e) => setIncludeAuthLocation(e.target.checked)}
            className="rounded border-slate-300 text-blue-600"
          />
          My authorized GPS
        </label>
        <label className="inline-flex items-center gap-1.5">
          <input
            type="checkbox"
            checked={generateAi}
            onChange={(e) => setGenerateAi(e.target.checked)}
            className="rounded border-slate-300 text-blue-600"
          />
          AI correlation
        </label>
        <label className="inline-flex items-center gap-1.5">
          <input
            type="checkbox"
            checked={executeSync}
            onChange={(e) => setExecuteSync(e.target.checked)}
            className="rounded border-slate-300 text-blue-600"
          />
          Run immediately (uncheck for Celery background job)
        </label>
      </div>

      {includeAuthLocation && (
        <div className="flex items-center gap-2 rounded-xl bg-blue-50 px-3 py-2 text-xs text-blue-800">
          <ShieldCheck className="h-4 w-4 shrink-0 text-blue-600" />
          <span>
            Authorized GPS lookup only reads your own consented location records; phone/IMEI targets
            never trigger GPS tracking.
          </span>
        </div>
      )}

      {error && <ErrorAlert message={error} onDismiss={() => setError(null)} />}
    </form>
  );
};
