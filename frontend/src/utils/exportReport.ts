import { jsPDF } from "jspdf";
import type { IntelligenceFinding, InvestigateResponse } from "../api/types";

export function downloadJson(filename: string, data: unknown): void {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function collectAllFindings(inv: InvestigateResponse): IntelligenceFinding[] {
  const idFindings = (inv.identity?.findings as IntelligenceFinding[] | undefined) ?? [];
  return [...idFindings, ...(inv.osint?.findings ?? [])];
}

export function exportInvestigationMarkdown(inv: InvestigateResponse): void {
  const findings = collectAllFindings(inv);
  const lines: string[] = [
    `# VYUHA TRACE Investigation Report`,
    `- **Investigation ID**: ${inv.investigation_id}`,
    `- **Target Type**: ${inv.input_type ?? "N/A"}`,
    `- **Status**: ${inv.status}`,
    `- **Created**: ${inv.created_at ?? "N/A"}`,
    `- **Generated**: ${new Date().toISOString()}`,
    "",
    `## AI Analysis (Secondary Interpretation)`,
    `- **Confidence**: ${inv.ai_analysis.confidence.toUpperCase()}`,
    `- **Summary**: ${inv.ai_analysis.summary || "N/A"}`,
    "",
    `## Location Assessment`,
    "```json",
    JSON.stringify(inv.location, null, 2),
    "```",
    "",
    `## Collected Findings (${findings.length})`,
  ];

  for (const f of findings) {
    lines.push(`### ${f.source_name} (${f.confidence_level} / ${f.verification_status})`);
    lines.push(`- **Finding ID**: ${f.finding_id}`);
    lines.push(`- **Type**: ${f.finding_type}`);
    lines.push(`- **Reference**: ${f.source_reference}`);
    lines.push(`- **Collected**: ${f.collected_at}`);
    lines.push("```json");
    lines.push(JSON.stringify(f.data, null, 2));
    lines.push("```");
    lines.push("");
  }

  const blob = new Blob([lines.join("\n")], { type: "text/markdown" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `vyuha-investigation-${inv.investigation_id}.md`;
  a.click();
  URL.revokeObjectURL(url);
}

export function exportInvestigationPdf(inv: InvestigateResponse): void {
  const doc = new jsPDF({ unit: "pt", format: "a4" });
  const findings = collectAllFindings(inv);
  const generatedAt = new Date().toISOString();
  let y = 48;

  const addLine = (text: string, size = 10, bold = false) => {
    if (y > 770) {
      doc.addPage();
      y = 48;
    }
    doc.setFont("helvetica", bold ? "bold" : "normal");
    doc.setFontSize(size);
    const wrapped = doc.splitTextToSize(text, 500);
    doc.text(wrapped, 48, y);
    y += wrapped.length * (size + 4) + 4;
  };

  // 1. Branding
  addLine("VYUHA TRACE — OSINT & Location Intelligence Report", 16, true);
  addLine(`Report Generated: ${generatedAt}`, 9);
  y += 6;

  // 2. Investigation Overview
  addLine("1. Investigation Overview", 12, true);
  addLine(`Investigation ID: ${inv.investigation_id}`);
  addLine(`Target Type: ${(inv.input_type ?? "unknown").toUpperCase()} | Status: ${inv.status}`);
  addLine(`Created: ${inv.created_at ?? "N/A"} | Completed: ${inv.completed_at ?? "N/A"}`);
  addLine(`Total Findings: ${findings.length}`);
  y += 4;

  // 3. Executive Summary & 7. AI Analysis
  addLine("2. Executive Summary & AI Analysis (Secondary Interpretation)", 12, true);
  addLine(`AI Confidence: ${(inv.ai_analysis.confidence || "Not assessed").toUpperCase()}`);
  addLine(inv.ai_analysis.summary || "AI analysis unavailable or not requested.");
  y += 4;

  // 4 & 5. Findings, Evidence & Source References
  addLine("3. Findings, Evidence & Source References", 12, true);
  if (findings.length === 0) {
    addLine("No primary findings collected.");
  } else {
    for (const f of findings.slice(0, 25)) {
      addLine(
        `• [${f.source_name}] (${f.finding_type}) | ${f.confidence_level} / ${f.verification_status}`,
        10,
        true
      );
      addLine(`  ID: ${f.finding_id} | Ref: ${f.source_reference}`, 9);
      addLine(`  Collected: ${f.collected_at}`, 9);
    }
  }
  y += 4;

  // 6. Timeline
  addLine("4. Chronological Timeline", 12, true);
  const sorted = [...findings].sort(
    (a, b) => new Date(a.collected_at).getTime() - new Date(b.collected_at).getTime()
  );
  for (const f of sorted.slice(0, 20)) {
    addLine(`- ${f.collected_at}: ${f.source_name} (${f.source_reference})`, 9);
  }
  y += 4;

  // 8. Limitations & Disclaimers
  addLine("5. Limitations & Legal Disclaimers", 12, true);
  const lims = inv.ai_analysis.limitations ?? [];
  if (lims.length === 0) {
    addLine("• Public OSINT and AI summaries are not authoritative proof of identity or live GPS.");
  } else {
    for (const l of lims) {
      addLine(`• ${l}`, 9);
    }
  }

  doc.save(`vyuha-investigation-${inv.investigation_id}.pdf`);
}
