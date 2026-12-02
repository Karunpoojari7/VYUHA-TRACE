import { apiClient } from "./client";
import type { InvestigateRequest, InvestigateResponse, InvestigationSummary } from "./types";

export const investigateApi = {
  async run(payload: InvestigateRequest): Promise<InvestigateResponse> {
    const { data } = await apiClient.post<InvestigateResponse>("/investigate", payload);
    return data;
  },
  async list(
    limit = 25,
    offset = 0,
    filters?: { status?: string; input_type?: string }
  ): Promise<InvestigationSummary[]> {
    const { data } = await apiClient.get<InvestigationSummary[]>("/investigate", {
      params: {
        limit,
        offset,
        ...(filters?.status ? { status: filters.status } : {}),
        ...(filters?.input_type ? { input_type: filters.input_type } : {}),
      },
    });
    return data;
  },
  async get(investigationId: string): Promise<InvestigateResponse> {
    const { data } = await apiClient.get<InvestigateResponse>(`/investigate/${investigationId}`);
    return data;
  },
  async cancel(investigationId: string): Promise<{ success: boolean; status: string; cancelled: boolean }> {
    const { data } = await apiClient.post<{ success: boolean; status: string; cancelled: boolean }>(
      `/investigate/${investigationId}/cancel`
    );
    return data;
  },
};
