"""Identity Service Pydantic v2 request and response schemas."""

from typing import Any

from pydantic import BaseModel, Field

from app.core.findings import IntelligenceFinding


class PhoneIntelligenceRequest(BaseModel):
    phone_number: str = Field(min_length=4, max_length=32)
    default_region: str | None = Field(default="IN", min_length=2, max_length=2)


class EmailIntelligenceRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    check_dns: bool = True


class UsernameIntelligenceRequest(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    platforms: list[str] | None = None


class IPIntelligenceRequest(BaseModel):
    ip_address: str = Field(min_length=3, max_length=64)


class IMEIValidationRequest(BaseModel):
    imei: str = Field(min_length=14, max_length=20)


class IdentityResponse(BaseModel):
    success: bool = True
    identifier_type: str
    normalized_value: str
    is_valid: bool
    metadata: dict[str, Any] = Field(default_factory=dict)
    findings: list[IntelligenceFinding] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
