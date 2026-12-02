import { apiClient } from "./client";
import type {
  AIAnalysisResult,
  AIAskResponse,
  AIReportResponse,
  AIStatusResponse,
  IntelligenceFinding,
} from "./types";

export const aiApi = {
  async getStatus(): Promise<AIStatusResponse> {
    const { data } = await apiClient.get<AIStatusResponse>("/ai/status");
    return data;
  },
  async analyze(payload: {
    investigation_id?: string | null;
    identifiers_analyzed?: Array<Record<string, string>>;
    findings: IntelligenceFinding[];
    location_context?: Record<string, unknown> | null;
  }): Promise<AIAnalysisResult> {
    const { data } = await apiClient.post<AIAnalysisResult>("/ai/analyze", payload);
    return data;
  },
  async generateReport(payload: {
    investigation_id?: string | null;
    title: string;
    identifiers_analyzed?: Array<Record<string, string>>;
    findings: IntelligenceFinding[];
    location_context?: Record<string, unknown> | null;
  }): Promise<AIReportResponse> {
    const { data } = await apiClient.post<AIReportResponse>("/ai/report", payload);
    return data;
  },
  async listReports(limit = 25): Promise<AIReportResponse[]> {
    const { data } = await apiClient.get<AIReportResponse[]>("/ai/reports", {
      params: { limit },
    });
    return data;
  },
  async ask(payload: {
    investigation_id?: string | null;
    question: string;
    findings?: IntelligenceFinding[];
    location_context?: Record<string, unknown> | null;
  }): Promise<AIAskResponse> {
    const { data } = await apiClient.post<AIAskResponse>("/ai/ask", payload);
    return data;
  },
};
