import { apiClient } from "./client";
import type { OsintJobResponse } from "./types";

export const osintApi = {
  async createJob(payload: {
    query_type: "domain" | "username" | "email" | "ip";
    value: string;
    providers?: string[];
    idempotency_key?: string;
    execute_sync?: boolean;
  }): Promise<OsintJobResponse> {
    const { data } = await apiClient.post<OsintJobResponse>("/osint/jobs", payload);
    return data;
  },
  async listJobs(limit = 25): Promise<OsintJobResponse[]> {
    const { data } = await apiClient.get<OsintJobResponse[]>("/osint/jobs", {
      params: { limit },
    });
    return data;
  },
  async getJob(jobId: string): Promise<OsintJobResponse> {
    const { data } = await apiClient.get<OsintJobResponse>(`/osint/jobs/${jobId}`);
    return data;
  },
  async cancelJob(jobId: string): Promise<OsintJobResponse> {
    const { data } = await apiClient.post<OsintJobResponse>(`/osint/jobs/${jobId}/cancel`);
    return data;
  },
};
