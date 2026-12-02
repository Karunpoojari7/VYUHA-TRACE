import React from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Brain, Fingerprint, Globe, MapPin, ShieldCheck } from "lucide-react";
import { investigateApi } from "../api/investigate";
import { Badge, confidenceVariant } from "../components/common/Badge";
import { EmptyState } from "../components/common/EmptyState";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { UniversalSearch } from "../components/intelligence/UniversalSearch";
import { useAuth } from "../context/AuthContext";

const SERVICE_SHORTCUTS = [
  {
    to: "/identity",
    icon: Fingerprint,
    title: "Identity Intelligence",
    desc: "Phone, email, username, IP, and IMEI validation.",
  },
  {
    to: "/location",
    icon: MapPin,
    title: "Location Intelligence",
    desc: "Consent-based GPS, sharing sessions, and IP GeoIP.",
  },
  {
    to: "/osint",
    icon: Globe,
    title: "OSINT Intelligence",
    desc: "DNS, RDAP, Certificate Transparency, and public profiles.",
  },
  {
    to: "/ai",
    icon: Brain,
    title: "AI Intelligence",
    desc: "Evidence correlation, contradiction checks, and reports.",
  },
];

export const HomePage: React.FC = () => {
  const { user } = useAuth();
  const { data: recent, isLoading } = useQuery({
    queryKey: ["investigations", "recent"],
    queryFn: () => investigateApi.list(5),
  });

  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Intelligence Workspace
            </h1>
            <p className="text-sm text-slate-500">
              Welcome back, {user?.username}. Run a unified investigation or open a core service.
            </p>
          </div>
          <Link
            to="/settings"
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
            Account &amp; Privacy Controls
          </Link>
        </div>

        <UniversalSearch />
      </section>

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-500">
          Core Intelligence Services
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {SERVICE_SHORTCUTS.map(({ to, icon: Icon, title, desc }) => (
            <Link
              key={to}
              to={to}
              className="group rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-blue-300 hover:shadow"
            >
              <div className="mb-3 inline-flex rounded-xl bg-blue-50 p-2.5 text-blue-600 group-hover:bg-blue-600 group-hover:text-white">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-500">{desc}</p>
            </Link>
          ))}
        </div>
      </section>

      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500">
            Recent Investigations
          </h2>
          <Link
            to="/history"
            className="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 hover:text-blue-800"
          >
            View all
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {isLoading ? (
          <LoadingSpinner label="Loading recent investigations..." />
        ) : !recent || recent.length === 0 ? (
          <EmptyState
            title="No investigations yet"
            description="Submit an identifier in the search bar above to start your first investigation."
          />
        ) : (
          <div className="divide-y divide-slate-100 rounded-2xl border border-slate-200 bg-white shadow-sm">
            {recent.map((inv) => (
              <Link
                key={inv.investigation_id}
                to={`/investigations/${inv.investigation_id}`}
                className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5 transition hover:bg-slate-50"
              >
                <div className="flex items-center gap-3">
                  <Badge variant="indigo">{inv.input_type.toUpperCase()}</Badge>
                  <span className="font-mono text-xs text-slate-600">{inv.investigation_id}</span>
                </div>
                <div className="flex items-center gap-3 text-xs text-slate-500">
                  <Badge variant={confidenceVariant(inv.ai_confidence)}>
                    {inv.ai_confidence.toUpperCase()}
                  </Badge>
                  <span>{new Date(inv.created_at).toLocaleString()}</span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
};
