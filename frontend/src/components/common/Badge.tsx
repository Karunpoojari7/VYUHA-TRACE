import React from "react";

export type BadgeVariant =
  | "verified"
  | "high"
  | "medium"
  | "low"
  | "unverified"
  | "inconclusive"
  | "conflicting"
  | "neutral"
  | "indigo";

const STYLES: Record<BadgeVariant, string> = {
  verified: "bg-emerald-50 text-emerald-700 border-emerald-200",
  high: "bg-blue-50 text-blue-700 border-blue-200",
  medium: "bg-amber-50 text-amber-700 border-amber-200",
  low: "bg-orange-50 text-orange-700 border-orange-200",
  unverified: "bg-slate-100 text-slate-700 border-slate-200",
  inconclusive: "bg-amber-50 text-amber-800 border-amber-200",
  conflicting: "bg-rose-50 text-rose-700 border-rose-200",
  neutral: "bg-slate-100 text-slate-600 border-slate-200",
  indigo: "bg-indigo-50 text-indigo-700 border-indigo-200",
};

export function confidenceVariant(level?: string | null): BadgeVariant {
  if (!level) return "neutral";
  const norm = level.toLowerCase();
  if (norm === "verified") return "verified";
  if (norm === "high") return "high";
  if (norm === "medium") return "medium";
  if (norm === "low") return "low";
  return "unverified";
}

export function formatConfidenceLabel(level?: string | null): string {
  if (!level || !level.trim()) return "Not assessed";
  return level.toUpperCase();
}

export function verificationVariant(status?: string | null): BadgeVariant {
  const norm = (status || "").toLowerCase();
  if (norm === "verified") return "verified";
  if (norm === "partial") return "inconclusive";
  if (norm === "disputed") return "conflicting";
  return "unverified";
}

export function formatVerificationLabel(status?: string | null): string {
  const norm = (status || "").toLowerCase();
  if (norm === "verified") return "Verified";
  if (norm === "partial") return "Inconclusive";
  if (norm === "disputed") return "Conflicting";
  return "Unverified";
}

export const Badge: React.FC<{ variant?: BadgeVariant; children: React.ReactNode }> = ({
  variant = "neutral",
  children,
}) => (
  <span
    className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${STYLES[variant]}`}
  >
    {children}
  </span>
);
