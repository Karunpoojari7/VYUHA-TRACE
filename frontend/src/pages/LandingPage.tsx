import React from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Brain, Fingerprint, Globe, Lock, MapPin, Shield } from "lucide-react";

const CAPABILITIES = [
  {
    icon: Fingerprint,
    title: "Identity Intelligence",
    desc: "Validate phone numbers, email DNS posture, public usernames, IPv4/IPv6 addresses, and IMEI Luhn/TAC metadata.",
  },
  {
    icon: MapPin,
    title: "Consent-Based Location",
    desc: "Manage explicit revocable GPS consents, sharing sessions, approximate IP geolocation, and public geospatial evidence.",
  },
  {
    icon: Globe,
    title: "OSINT Intelligence",
    desc: "Query DNS, RDAP, Certificate Transparency, and allowlisted public profiles through SSRF-hardened adapters.",
  },
  {
    icon: Brain,
    title: "AI Correlation",
    desc: "Synthesize findings with optional local Ollama inference, contradiction checks, and evidence-capped confidence.",
  },
];

export const LandingPage: React.FC = () => (
  <div className="min-h-screen bg-slate-50 text-slate-900">
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
        <div className="flex items-center gap-2.5 font-semibold">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-white">
            <Shield className="h-4 w-4" />
          </span>
          <span className="text-base">VYUHA TRACE</span>
        </div>
        <div className="flex items-center gap-3">
          <Link
            to="/login"
            className="rounded-lg px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            Sign in
          </Link>
          <Link
            to="/register"
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            Create account
          </Link>
        </div>
      </div>
    </header>

    <main className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
      <div className="max-w-3xl">
        <div className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700">
          <Lock className="h-3.5 w-3.5" />
          Local-first, consent-enforced intelligence platform
        </div>
        <h1 className="mt-5 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
          Evidence-grounded OSINT and authorized location intelligence.
        </h1>
        <p className="mt-5 text-lg leading-relaxed text-slate-600">
          VYUHA TRACE unifies digital identifier validation, public-source OSINT collection,
          consent-based geospatial tracking, and optional local AI correlation—with strict
          provenance and zero fabricated findings.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            to="/register"
            className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white shadow-sm hover:bg-blue-700"
          >
            Get started
            <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            to="/login"
            className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Sign in to workspace
          </Link>
        </div>
      </div>

      <div className="mt-16 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {CAPABILITIES.map(({ icon: Icon, title, desc }) => (
          <div
            key={title}
            className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
          >
            <div className="mb-4 inline-flex rounded-xl bg-indigo-50 p-2.5 text-indigo-600">
              <Icon className="h-5 w-5" />
            </div>
            <h2 className="text-base font-semibold text-slate-900">{title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">{desc}</p>
          </div>
        ))}
      </div>
    </main>
  </div>
);
