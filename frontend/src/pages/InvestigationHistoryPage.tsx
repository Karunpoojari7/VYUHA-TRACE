import React, { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, History, Search } from "lucide-react";
import { investigateApi } from "../api/investigate";
import { Badge, confidenceVariant } from "../components/common/Badge";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorAlert } from "../components/common/ErrorAlert";
import { LoadingSpinner } from "../components/common/LoadingSpinner";

const PAGE_SIZE = 15;

export const InvestigationHistoryPage: React.FC = () => {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [page, setPage] = useState(0);

  const { data, isLoading, error } = useQuery({
    queryKey: ["investigations", "history", page, statusFilter, typeFilter],
    queryFn: () =>
      investigateApi.list(PAGE_SIZE, page * PAGE_SIZE, {
        status: statusFilter || undefined,
        input_type: typeFilter || undefined,
      }),
  });

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return (data ?? []).filter((inv) => {
      if (q && !inv.investigation_id.toLowerCase().includes(q) && !inv.input_type.toLowerCase().includes(q)) {
        return false;
      }
      if (dateFrom) {
        const created = new Date(inv.created_at).getTime();
        const minDate = new Date(dateFrom).getTime();
        if (created < minDate) return false;
      }
      return true;
    });
  }, [data, search, dateFrom]);

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-blue-50 p-2.5 text-blue-600">
          <History className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Investigation History</h1>
          <p className="text-sm text-slate-500">
            Search, filter, and inspect all unified investigations owned by your account.
          </p>
        </div>
      </div>

      <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            aria-label="Search investigations"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search investigation ID..."
            className="w-full rounded-xl border border-slate-200 py-2 pl-9 pr-3 text-xs focus:border-blue-500 focus:outline-none"
          />
        </div>

        <select
          aria-label="Filter by status"
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(0);
          }}
          className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-700"
        >
          <option value="">All statuses</option>
          <option value="completed">Completed</option>
          <option value="pending">Pending</option>
          <option value="running">Running</option>
          <option value="cancelled">Cancelled</option>
        </select>

        <select
          aria-label="Filter by target type"
          value={typeFilter}
          onChange={(e) => {
            setTypeFilter(e.target.value);
            setPage(0);
          }}
          className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-700"
        >
          <option value="">All target types</option>
          <option value="email">Email</option>
          <option value="domain">Domain</option>
          <option value="ip">IP</option>
          <option value="username">Username</option>
          <option value="phone">Phone</option>
          <option value="imei">IMEI</option>
        </select>

        <input
          type="date"
          aria-label="Filter from date"
          value={dateFrom}
          onChange={(e) => setDateFrom(e.target.value)}
          className="rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-700"
        />
      </div>

      {isLoading ? (
        <LoadingSpinner label="Loading investigation history..." />
      ) : error ? (
        <ErrorAlert message="Failed to load investigation history." />
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No investigations found"
          description="Try adjusting your filters or run a new search from the Home page."
          action={
            <Link
              to="/home"
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              Go to Home
            </Link>
          }
        />
      ) : (
        <>
          <div className="divide-y divide-slate-100 rounded-2xl border border-slate-200 bg-white shadow-sm">
            {filtered.map((inv) => (
              <Link
                key={inv.investigation_id}
                to={`/investigations/${inv.investigation_id}`}
                className="flex flex-wrap items-center justify-between gap-3 px-5 py-4 transition hover:bg-slate-50"
              >
                <div className="flex items-center gap-3">
                  <Badge variant="indigo">{inv.input_type.toUpperCase()}</Badge>
                  <span className="font-mono text-xs text-slate-700">{inv.investigation_id}</span>
                </div>
                <div className="flex items-center gap-3 text-xs text-slate-500">
                  <Badge variant={inv.status === "completed" ? "verified" : "unverified"}>
                    {inv.status}
                  </Badge>
                  <Badge variant={confidenceVariant(inv.ai_confidence)}>
                    {inv.ai_confidence.toUpperCase()}
                  </Badge>
                  <span>{new Date(inv.created_at).toLocaleString()}</span>
                </div>
              </Link>
            ))}
          </div>

          <div className="flex items-center justify-between text-xs text-slate-600">
            <span>Page {page + 1}</span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page === 0}
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-white px-3 py-1.5 font-medium disabled:opacity-50"
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                Previous
              </button>
              <button
                type="button"
                disabled={(data?.length ?? 0) < PAGE_SIZE}
                onClick={() => setPage((p) => p + 1)}
                className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-white px-3 py-1.5 font-medium disabled:opacity-50"
              >
                Next
                <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
