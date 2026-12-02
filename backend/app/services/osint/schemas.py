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
