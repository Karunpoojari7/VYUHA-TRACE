import "@testing-library/jest-dom/vitest";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { FindingCard } from "../components/intelligence/FindingCard";
import { EvidenceExplorer } from "../components/intelligence/EvidenceExplorer";
import { RelationshipExplorer } from "../components/intelligence/RelationshipExplorer";
import {
  InvestigationTimeline,
  buildTimelineEvents,
} from "../components/intelligence/InvestigationTimeline";
import { AIAnalysisPanel } from "../components/intelligence/AIAnalysisPanel";
import {
  formatConfidenceLabel,
  formatVerificationLabel,
} from "../components/common/Badge";
import {
  downloadJson,
  exportInvestigationMarkdown,
  exportInvestigationPdf,
} from "../utils/exportReport";
import type { IntelligenceFinding, InvestigateResponse } from "../api/types";

const SAMPLE_FINDINGS: IntelligenceFinding[] = [
  {
    finding_id: "f-101",
    finding_type: "directly_observed_fact",
    source_name: "dnspython_resolver",
    source_reference: "dns:example.com",
    observed_at: "2026-12-01T10:00:00Z",
    collected_at: "2026-12-01T10:05:00Z",
    verification_status: "verified",
    confidence_level: "HIGH",
    data: { domain: "example.com", ip: "93.184.216.34", contact: "admin@example.com" },
    limitations: ["DNS records reflect resolver view."],
  },
  {
    finding_id: "f-102",
    finding_type: "provider_reported_info",
    source_name: "osint_username_github",
    source_reference: "https://github.com/octocat",
    observed_at: null,
    collected_at: "2026-12-01T10:10:00Z",
    verification_status: "partial",
    confidence_level: "MEDIUM",
    data: { platform: "github", username: "octocat", status: "found" },
    limitations: ["Handle match does not prove ownership."],
  },
  {
    finding_id: "f-103",
    finding_type: "ai_interpretation",
    source_name: "ollama_synthesizer",
    source_reference: "ai:summary",
    observed_at: null,
    collected_at: "2026-12-01T10:15:00Z",
    verification_status: "verified", // Should be downgraded to Unverified in UI
    confidence_level: "LOW",
    data: { note: "AI hypothesis" },
    limitations: ["AI output is secondary."],
  },
];

describe("Phase 2 Intelligence Results Experience", () => {
  it("renders FindingCard with provenance, limitations, and never marks AI as Verified", () => {
    render(<FindingCard finding={SAMPLE_FINDINGS[2]} />);
    expect(screen.getByText(/Finding ID: f-103/i)).toBeInTheDocument();
    expect(screen.getByText("Unverified")).toBeInTheDocument();
    expect(screen.queryByText("Verified")).not.toBeInTheDocument();

    fireEvent.click(screen.getByText(/Inspect collected evidence/i));
    expect(screen.getByText(/AI hypothesis/)).toBeInTheDocument();
  });

  it("formats confidence and verification labels accurately", () => {
    expect(formatConfidenceLabel(null)).toBe("Not assessed");
    expect(formatConfidenceLabel("high")).toBe("HIGH");
    expect(formatVerificationLabel("verified")).toBe("Verified");
    expect(formatVerificationLabel("partial")).toBe("Inconclusive");
    expect(formatVerificationLabel("disputed")).toBe("Conflicting");
    expect(formatVerificationLabel("unverified")).toBe("Unverified");
  });

  it("filters findings in EvidenceExplorer by search, type, and verification status", () => {
    render(<EvidenceExplorer findings={SAMPLE_FINDINGS} />);
    expect(screen.getByText(/Evidence Explorer \(3 of 3\)/)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Filter by verification status"), {
      target: { value: "partial" },
    });
    expect(screen.getByText(/Evidence Explorer \(1 of 3\)/)).toBeInTheDocument();
    expect(screen.getByText(/Finding ID: f-102/)).toBeInTheDocument();
  });

  it("extracts traceable relationships strictly from collected findings", () => {
    render(<RelationshipExplorer findings={SAMPLE_FINDINGS} />);
    expect(screen.getByText("admin@example.com")).toBeInTheDocument();
    expect(screen.getByText("93.184.216.34")).toBeInTheDocument();
    expect(screen.getByText("octocat")).toBeInTheDocument();
    expect(screen.getAllByText(/Finding f-101/).length).toBeGreaterThan(0);
  });

  it("orders timeline chronologically and supports filtering", () => {
    const events = buildTimelineEvents(
      SAMPLE_FINDINGS,
      "2026-12-01T09:59:00Z",
      "2026-12-01T10:20:00Z"
    );
    expect(events[0].id).toBe("inv-created");
    expect(events[events.length - 1].id).toBe("inv-completed");

    render(<InvestigationTimeline findings={SAMPLE_FINDINGS} />);
    fireEvent.change(screen.getByLabelText("Filter timeline by source"), {
      target: { value: "dnspython_resolver" },
    });
    expect(screen.getByText(/Investigation Timeline \(1\)/)).toBeInTheDocument();
  });

  it("renders AI unavailable state gracefully when summary is empty", () => {
    render(
      <AIAnalysisPanel
        aiAnalysis={{ summary: "", confidence: "unverified", limitations: [], ollama_used: false }}
        findings={SAMPLE_FINDINGS}
      />
    );
    expect(screen.getByText(/Ollama Unavailable/i)).toBeInTheDocument();
    expect(screen.getByText(/AI synthesis was not generated/i)).toBeInTheDocument();
  });

  it("exports JSON, Markdown, and PDF reports without errors", () => {
    const createObjUrl = vi.fn(() => "blob:mock");
    const revokeObjUrl = vi.fn();
    globalThis.URL.createObjectURL = createObjUrl;
    globalThis.URL.revokeObjectURL = revokeObjUrl;

    const inv: InvestigateResponse = {
      success: true,
      investigation_id: "inv-test-1",
      status: "completed",
      input_type: "domain",
      created_at: "2026-12-01T10:00:00Z",
      completed_at: "2026-12-01T10:20:00Z",
      identity: {},
      osint: { findings: SAMPLE_FINDINGS, sources: ["dnspython_resolver"] },
      location: { available: false, precision: "none" },
      ai_analysis: { summary: "Test summary", confidence: "high", limitations: ["Limit 1"] },
    };

    downloadJson("test.json", inv);
    exportInvestigationMarkdown(inv);
    expect(createObjUrl).toHaveBeenCalledTimes(2);
    expect(() => exportInvestigationPdf(inv)).not.toThrow();
  });
});
