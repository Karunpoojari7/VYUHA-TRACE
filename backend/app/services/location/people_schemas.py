"""Pydantic schemas for consent-based people location sharing."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class InvitationCreateRequest(BaseModel):
    relationship_label: str | None = Field(default=None, max_length=64)
    expires_in_hours: int = Field(default=48, ge=1, le=168)


class InvitationCreateResponse(BaseModel):
    id: str
    invitation_token: str
    relationship_label: str | None = None
    expires_at: datetime
    created_at: datetime


class InvitationSummaryResponse(BaseModel):
    id: str
    relationship_label: str | None = None
    status: str  # pending | accepted | rejected | revoked | expired
    expires_at: datetime
    accepted_at: datetime | None = None
    rejected_at: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime


class InvitationTokenRequest(BaseModel):
    token: str = Field(min_length=8, max_length=128)
    relationship_label: str | None = Field(default=None, max_length=64)


class InvitationPreviewResponse(BaseModel):
    invitation_id: str
    inviter_username: str
    relationship_label: str | None = None
    expires_at: datetime


class ConnectionResponse(BaseModel):
    id: str
    contact_user_id: str
    contact_username: str
    relationship_label: str | None = None
    connection_status: str
    sharing_to_me: bool
    i_share_with_them: bool
    history_to_me: bool
    i_share_history_with_them: bool
    contact_sharing_status: str
    accepted_at: datetime


class ConnectionPermissionsRequest(BaseModel):
    share_my_location: bool | None = None
    share_my_history: bool | None = None
    relationship_label: str | None = Field(default=None, max_length=64)


class SharingControlRequest(BaseModel):
    action: Literal["start", "pause", "resume", "stop", "configure"]
    duration_minutes: int | None = Field(default=None, ge=1, le=1440)
    precision_mode: Literal["precise", "approximate"] | None = None
    allow_history_sharing: bool | None = None
    allow_background_sharing: bool | None = None


class SharingStatusResponse(BaseModel):
    sharing_status: str  # active | paused | stopped
    precision_mode: str
    allow_history_sharing: bool
    allow_background_sharing: bool
    started_at: datetime | None = None
    expires_at: datetime | None = None
    paused_at: datetime | None = None
    stopped_at: datetime | None = None


class SharedContactLocationResponse(BaseModel):
    connection_id: str
    contact_user_id: str
    contact_username: str
    relationship_label: str | None = None
    sharing_status: str
    freshness: str  # live | last_known | stale | paused | stopped
    precision_level: str
    latitude: float | None = None
    longitude: float | None = None
    accuracy_meters: float | None = None
    captured_at: datetime | None = None
    history_enabled: bool = False


class ContactHistoryItemResponse(BaseModel):
    id: str
    latitude: float
    longitude: float
    accuracy_meters: float | None = None
    precision_level: str
    captured_at: datetime
    retention_expires_at: datetime
