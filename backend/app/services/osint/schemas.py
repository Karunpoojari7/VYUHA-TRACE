"""OSINT Service Pydantic v2 schemas."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.core.findings import IntelligenceFinding


class OsintJobCreateRequest(BaseModel):
    query_type: Literal["domain", "username", "email", "ip"]
    value: str = Field(min_length=2, max_length=255)
    providers: list[str] | None = None
    idempotency_key: str | None = Field(default=None, max_length=128)
    execute_sync: bool = Field(
        default=True,
        description="If true, execute providers immediately in-process; if false, dispatch Celery job.",
    )


class OsintJobResponse(BaseModel):
    job_id: str
    query_type: str
    status: str
    selected_providers: list[str]
    cancelled: bool
    provider_errors: dict[str, str] | None = None
    findings: list[IntelligenceFinding] = Field(default_factory=list)
    findings_summary: dict[str, Any] | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class OsintCategoryLookupRequest(BaseModel):
    value: str = Field(min_length=2, max_length=255)
    idempotency_key: str | None = Field(default=None, max_length=128)


class OsintMobileLookupRequest(BaseModel):
    value: str = Field(min_length=3, max_length=64)
    default_region: str | None = Field(default="IN", max_length=4)


class OsintSourceHealthItem(BaseModel):
    source_id: str
    display_name: str
    category: str
    check_type: Literal["local", "network", "config"] = "network"
    status: Literal["up", "down", "unconfigured"]
    latency_ms: int | None = None
    last_checked_utc: datetime
    details: str


class OsintSourcesHealthResponse(BaseModel):
    checked_at_utc: datetime
    overall_status: str
    sources: list[OsintSourceHealthItem]
