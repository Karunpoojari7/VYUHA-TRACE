import { apiClient, clearTokens, getRefreshToken, setTokens } from "./client";
import type { SessionResponse, TokenResponse, UserResponse } from "./types";

export const authApi = {
  async register(payload: { email: string; username: string; password: string }): Promise<UserResponse> {
    const { data } = await apiClient.post<UserResponse>("/auth/register", payload);
    return data;
  },

  async login(payload: { email: string; password: string }): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>("/auth/login", payload);
    setTokens(data.access_token, data.refresh_token);
    return data;
  },

  async logout(): Promise<void> {
    const refreshToken = getRefreshToken();
    try {
      if (refreshToken) {
        await apiClient.post("/auth/logout", { refresh_token: refreshToken });
      }
    } finally {
      clearTokens();
    }
  },

  async me(): Promise<UserResponse> {
    const { data } = await apiClient.get<UserResponse>("/auth/me");
    return data;
  },

  async listSessions(): Promise<SessionResponse[]> {
    const { data } = await apiClient.get<SessionResponse[]>("/auth/sessions");
    return data;
  },

  async revokeSession(sessionId: string): Promise<void> {
    await apiClient.delete(`/auth/sessions/${sessionId}`);
  },
};
