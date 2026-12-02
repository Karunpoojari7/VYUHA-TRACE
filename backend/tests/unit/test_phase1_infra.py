"""Phase 1 infrastructure, configuration, logging, and health endpoint tests."""

import json
import logging

import pytest
from httpx import AsyncClient

from app.core.config import get_settings
from app.core.logging import JsonFormatter


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "VYUHA TRACE"
    assert "version" in data
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_openapi_docs_available(client: AsyncClient) -> None:
    response = await client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "VYUHA TRACE"


def test_settings_loaded() -> None:
    settings = get_settings()
    assert settings.API_V1_PREFIX == "/api/v1"
    assert settings.ENCRYPTION_KEY != settings.HMAC_KEY


def test_json_formatter_redacts_sensitive_fields() -> None:
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="test.logger",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Auth attempt with Bearer supersecrettoken123",
        args=(),
        exc_info=None,
    )
    record.extra_data = {
        "password": "my-secret-password",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "safe_field": "ok",
    }
    output = json.loads(formatter.format(record))
    assert "supersecrettoken123" not in output["message"]
    assert "Bearer [REDACTED]" in output["message"]
    assert output["context"]["password"] == "[REDACTED]"
    assert output["context"]["latitude"] == "[REDACTED]"
    assert output["context"]["longitude"] == "[REDACTED]"
    assert output["context"]["safe_field"] == "ok"
