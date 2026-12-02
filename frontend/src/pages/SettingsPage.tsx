import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, ShieldAlert, Trash2 } from "lucide-react";
import { authApi } from "../api/auth";
import { extractErrorMessage } from "../api/client";
import { locationApi } from "../api/location";
import { Badge } from "../components/common/Badge";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorAlert } from "../components/common/ErrorAlert";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { useAuth } from "../context/AuthContext";

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [error, setError] = useState<string | null>(null);

  const sessionsQuery = useQuery({
    queryKey: ["auth", "sessions"],
    queryFn: authApi.listSessions,
  });

  const consentsQuery = useQuery({
    queryKey: ["location", "consents"],
    queryFn: locationApi.listConsents,
  });

  const revokeSessionMut = useMutation({
    mutationFn: (id: string) => authApi.revokeSession(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["auth", "sessions"] }),
    onError: (e) => setError(extractErrorMessage(e)),
  });

  const revokeConsentMut = useMutation({
    mutationFn: (id: string) => locationApi.revokeConsent(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["location", "consents"] }),
    onError: (e) => setError(extractErrorMessage(e)),
  });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Account &amp; Privacy Settings</h1>
        <p className="text-sm text-slate-500">
          Manage your active authentication sessions and explicit location-sharing consents.
        </p>
      </div>

      {error && <ErrorAlert message={error} onDismiss={() => setError(null)} />}

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900">Account Profile</h2>
        <dl className="mt-4 grid gap-4 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-xs text-slate-500">Username</dt>
            <dd className="font-medium text-slate-900">{user?.username}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500">Email</dt>
            <dd className="font-medium text-slate-900">{user?.email}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500">Role &amp; Status</dt>
            <dd className="flex items-center gap-2 pt-0.5">
              <Badge variant="indigo">{user?.role}</Badge>
              <Badge variant="verified">{user?.status}</Badge>
            </dd>
          </div>
        </dl>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <KeyRound className="h-4 w-4 text-blue-600" />
          <h2 className="text-base font-semibold text-slate-900">Active &amp; Recent Sessions</h2>
        </div>

        {sessionsQuery.isLoading ? (
          <LoadingSpinner />
        ) : !sessionsQuery.data?.length ? (
          <EmptyState title="No sessions found" description="No authentication sessions recorded." />
        ) : (
          <div className="divide-y divide-slate-100">
            {sessionsQuery.data.map((s) => (
              <div key={s.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                <div>
                  <p className="font-mono text-xs text-slate-700">{s.id}</p>
                  <p className="text-xs text-slate-500">
                    IP: {s.ip_address || "unknown"} • Created: {new Date(s.created_at).toLocaleString()}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {s.revoked_at ? (
                    <Badge variant="unverified">Revoked</Badge>
                  ) : (
                    <>
                      <Badge variant="verified">Active</Badge>
                      <button
                        type="button"
                        onClick={() => revokeSessionMut.mutate(s.id)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-rose-600 hover:bg-rose-50"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Revoke
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-indigo-600" />
          <h2 className="text-base font-semibold text-slate-900">Location Sharing Consents</h2>
        </div>

        {consentsQuery.isLoading ? (
          <LoadingSpinner />
        ) : !consentsQuery.data?.length ? (
          <EmptyState
            title="No location consents granted"
            description="You have not granted any device GPS sharing consents."
          />
        ) : (
          <div className="divide-y divide-slate-100">
            {consentsQuery.data.map((c) => (
              <div key={c.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                <div>
                  <p className="font-medium text-slate-900">{c.purpose}</p>
                  <p className="text-xs text-slate-500">
                    v{c.consent_version} • Expires: {new Date(c.expires_at).toLocaleString()}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {c.revoked_at ? (
                    <Badge variant="unverified">Revoked</Badge>
                  ) : (
                    <>
                      <Badge variant="verified">Active</Badge>
                      <button
                        type="button"
                        onClick={() => revokeConsentMut.mutate(c.id)}
                        className="rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-100"
                      >
                        Revoke consent
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
};
