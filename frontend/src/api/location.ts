import { apiClient } from "./client";
import type {
  ConsentResponse,
  DeviceResponse,
  IPGeolocationResponse,
  LocationEventResponse,
  LocationSessionResponse,
} from "./types";

export const locationApi = {
  async listDevices(): Promise<DeviceResponse[]> {
    const { data } = await apiClient.get<DeviceResponse[]>("/location/devices");
    return data;
  },
  async registerDevice(payload: {
    device_name: string;
    device_type: string;
    device_identifier: string;
  }): Promise<DeviceResponse> {
    const { data } = await apiClient.post<DeviceResponse>("/location/devices", payload);
    return data;
  },
  async listConsents(): Promise<ConsentResponse[]> {
    const { data } = await apiClient.get<ConsentResponse[]>("/location/consent");
    return data;
  },
  async grantConsent(payload: {
    purpose: string;
    consent_version?: string;
    device_id?: string | null;
    expires_in_hours?: number;
  }): Promise<ConsentResponse> {
    const { data } = await apiClient.post<ConsentResponse>("/location/consent", payload);
    return data;
  },
  async revokeConsent(consentId: string): Promise<ConsentResponse> {
    const { data } = await apiClient.delete<ConsentResponse>(`/location/consent/${consentId}`);
    return data;
  },
  async listSessions(): Promise<LocationSessionResponse[]> {
    const { data } = await apiClient.get<LocationSessionResponse[]>("/location/sessions");
    return data;
  },
  async startSession(payload: {
    device_id: string;
    consent_id: string;
    duration_hours?: number;
  }): Promise<LocationSessionResponse> {
    const { data } = await apiClient.post<LocationSessionResponse>("/location/sessions", payload);
    return data;
  },
  async stopSession(sessionId: string): Promise<LocationSessionResponse> {
    const { data } = await apiClient.post<LocationSessionResponse>(
      `/location/sessions/${sessionId}/stop`
    );
    return data;
  },
  async ingestGps(payload: {
    session_id: string;
    device_id: string;
    latitude: number;
    longitude: number;
    accuracy_meters: number;
    captured_at: string;
  }): Promise<LocationEventResponse> {
    const { data } = await apiClient.post<LocationEventResponse>("/location/gps", payload);
    return data;
  },
  async geolocateIp(ip_address: string): Promise<IPGeolocationResponse> {
    const { data } = await apiClient.post<IPGeolocationResponse>("/location/ip", { ip_address });
    return data;
  },
  async submitEvidence(payload: {
    source_url: string;
    latitude: number;
    longitude: number;
    observed_at?: string | null;
    description?: string | null;
  }): Promise<LocationEventResponse> {
    const { data } = await apiClient.post<LocationEventResponse>("/location/evidence", payload);
    return data;
  },
  async getLatest(): Promise<LocationEventResponse> {
    const { data } = await apiClient.get<LocationEventResponse>("/location/me/latest");
    return data;
  },
  async getHistory(limit = 50): Promise<LocationEventResponse[]> {
    const { data } = await apiClient.get<LocationEventResponse[]>("/location/me/history", {
      params: { limit },
    });
    return data;
  },
};
