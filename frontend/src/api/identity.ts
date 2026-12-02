import { apiClient } from "./client";
import type { IdentityResponse } from "./types";

export const identityApi = {
  async phone(phone_number: string, default_region = "IN"): Promise<IdentityResponse> {
    const { data } = await apiClient.post<IdentityResponse>("/identity/phone", {
      phone_number,
      default_region,
    });
    return data;
  },
  async email(email: string, check_dns = true): Promise<IdentityResponse> {
    const { data } = await apiClient.post<IdentityResponse>("/identity/email", {
      email,
      check_dns,
    });
    return data;
  },
  async username(username: string, platforms?: string[]): Promise<IdentityResponse> {
    const { data } = await apiClient.post<IdentityResponse>("/identity/username", {
      username,
      platforms,
    });
    return data;
  },
  async ip(ip_address: string): Promise<IdentityResponse> {
    const { data } = await apiClient.post<IdentityResponse>("/identity/ip", { ip_address });
    return data;
  },
  async imei(imei: string): Promise<IdentityResponse> {
    const { data } = await apiClient.post<IdentityResponse>("/identity/imei", { imei });
    return data;
  },
};
