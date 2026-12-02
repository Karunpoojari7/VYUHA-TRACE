"""Location Service Pydantic v2 schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ConsentCreateRequest(BaseModel):
    purpose: str = Field(min_length=5, max_length=255)
    consent_version: str = Field(default="1.0", max_length=32)
    device_id: str | None = None
    expires_in_hours: int = Field(default=24, ge=1, le=720)


class ConsentResponse(BaseModel):
    id: str
    user_id: str
    device_id: str | None
    purpose: str
    consent_version: str
    granted_at: datetime
    expires_at: datetime
    revoked_at: datetime | None


class DeviceRegisterRequest(BaseModel):
    device_name: str = Field(min_length=2, max_length=128)
    device_type: str = Field(default="mobile", max_length=32)
    device_identifier: str = Field(min_length=4, max_length=128)


class DeviceResponse(BaseModel):
    id: str
    owner_user_id: str
    device_name: str
    device_type: str
    is_active: bool
    created_at: datetime


class LocationSessionCreateRequest(BaseModel):
    device_id: str
    consent_id: str
    duration_hours: int = Field(default=4, ge=1, le=168)


class LocationSessionResponse(BaseModel):
    id: str
    user_id: str
    device_id: str
    consent_id: str
    status: str
    started_at: datetime
    stopped_at: datetime | None
    expires_at: datetime


class GPSIngestRequest(BaseModel):
    session_id: str
    device_id: str
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    accuracy_meters: float = Field(gt=0.0, le=50000.0)
    captured_at: datetime


class IPGeolocationRequest(BaseModel):
    ip_address: str = Field(min_length=3, max_length=64)


class PublicLocationEvidenceRequest(BaseModel):
    source_url: str = Field(min_length=8, max_length=1024)
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    observed_at: datetime | None = None
    description: str | None = Field(default=None, max_length=500)


class LocationEventResponse(BaseModel):
    id: str
    source_type: str
    precision_level: str
    latitude: float
    longitude: float
    accuracy_meters: float | None
    uncertainty_radius_km: float | None
    verification_status: str
    captured_at: datetime
    received_at: datetime
    retention_expires_at: datetime
    provenance: dict[str, Any] | None = None
