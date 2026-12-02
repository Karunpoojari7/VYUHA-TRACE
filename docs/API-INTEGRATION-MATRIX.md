# API INTEGRATION MATRIX

Maps every planned frontend/Android feature to its backend endpoint, request schema, response schema, and authentication requirement.

## 1. Authentication & Account Management
| Feature | Method & Endpoint | Request Schema | Response Schema | Auth Required |
|---|---|---|---|---|
| User Registration | `POST /api/v1/auth/register` | `RegisterRequest` (`email`, `username`, `password`) | `UserResponse` (`id`, `email`, `username`, `role`, `status`, `mfa_enabled`, `created_at`) | Public |
| User Login | `POST /api/v1/auth/login` | `LoginRequest` (`email`, `password`) | `TokenResponse` (`access_token`, `refresh_token`, `token_type`, `expires_in`, `session_id`) | Public |
| Token Refresh | `POST /api/v1/auth/refresh` | `RefreshRequest` (`refresh_token`) | `TokenResponse` | Public (Refresh Token) |
| Logout | `POST /api/v1/auth/logout` | `LogoutRequest` (`refresh_token`) | `{success, message}` | Bearer JWT |
| Current Profile | `GET /api/v1/auth/me` | — | `UserResponse` | Bearer JWT |
| List Sessions | `GET /api/v1/auth/sessions` | — | `SessionResponse[]` | Bearer JWT |
| Revoke Session | `DELETE /api/v1/auth/sessions/{session_id}` | — | `{success, session_id}` | Bearer JWT |

## 2. Unified Investigation & History
| Feature | Method & Endpoint | Request Schema | Response Schema | Auth Required |
|---|---|---|---|---|
| Unified Search / Investigate | `POST /api/v1/investigate` | `InvestigateRequest` (`input_type`, `value`, `services`, `options`, `idempotency_key`) | `InvestigateResponse` (`investigation_id`, `status`, `identity`, `osint`, `location`, `ai_analysis`) | Bearer JWT |
| Get Investigation | `GET /api/v1/investigate/{investigation_id}` | — | `InvestigateResponse` | Bearer JWT (Owner) |
| Cancel Investigation | `POST /api/v1/investigate/{investigation_id}/cancel` | — | `{success, investigation_id, status, cancelled}` | Bearer JWT (Owner) |
| List Investigations *(Gap -> Phase 1)* | `GET /api/v1/investigate` | Query: `limit`, `offset` | `InvestigationSummary[]` | Bearer JWT (Owner) |

## 3. Identity Intelligence
| Feature | Method & Endpoint | Request Schema | Response Schema | Auth Required |
|---|---|---|---|---|
| Phone Intelligence | `POST /api/v1/identity/phone` | `PhoneIntelligenceRequest` (`phone_number`, `default_region`) | `IdentityResponse` | Bearer JWT |
| Email Intelligence | `POST /api/v1/identity/email` | `EmailIntelligenceRequest` (`email`, `check_dns`) | `IdentityResponse` | Bearer JWT |
| Username Intelligence | `POST /api/v1/identity/username` | `UsernameIntelligenceRequest` (`username`, `platforms`) | `IdentityResponse` | Bearer JWT |
| IP Intelligence | `POST /api/v1/identity/ip` | `IPIntelligenceRequest` (`ip_address`) | `IdentityResponse` | Bearer JWT |
| IMEI Validation | `POST /api/v1/identity/imei` | `IMEIValidationRequest` (`imei`) | `IdentityResponse` | Bearer JWT |

## 4. Location Intelligence & Android Sync
| Feature | Method & Endpoint | Request Schema | Response Schema | Auth Required |
|---|---|---|---|---|
| Register Device | `POST /api/v1/location/devices` | `DeviceRegisterRequest` (`device_name`, `device_type`, `device_identifier`) | `DeviceResponse` | Bearer JWT |
| List Devices *(Gap -> Phase 1)* | `GET /api/v1/location/devices` | — | `DeviceResponse[]` | Bearer JWT (Owner) |
| Grant Consent | `POST /api/v1/location/consent` | `ConsentCreateRequest` (`purpose`, `consent_version`, `device_id`, `expires_in_hours`) | `ConsentResponse` | Bearer JWT |
| List Consents *(Gap -> Phase 1)* | `GET /api/v1/location/consent` | — | `ConsentResponse[]` | Bearer JWT (Owner) |
| Revoke Consent | `DELETE /api/v1/location/consent/{consent_id}` | — | `ConsentResponse` | Bearer JWT (Owner) |
| Start Sharing Session | `POST /api/v1/location/sessions` | `LocationSessionCreateRequest` (`device_id`, `consent_id`, `duration_hours`) | `LocationSessionResponse` | Bearer JWT (Owner) |
| List Sessions *(Gap -> Phase 1)* | `GET /api/v1/location/sessions` | — | `LocationSessionResponse[]` | Bearer JWT (Owner) |
| Stop Sharing Session | `POST /api/v1/location/sessions/{session_id}/stop` | — | `LocationSessionResponse` | Bearer JWT (Owner) |
| Ingest Authorized GPS | `POST /api/v1/location/gps` | `GPSIngestRequest` (`session_id`, `device_id`, `latitude`, `longitude`, `accuracy_meters`, `captured_at`) | `LocationEventResponse` | Bearer JWT (Owner + Active Consent) |
| IP Geolocation | `POST /api/v1/location/ip` | `IPGeolocationRequest` (`ip_address`) | `{available, precision, ...}` | Bearer JWT |
| Submit Public Evidence | `POST /api/v1/location/evidence` | `PublicLocationEvidenceRequest` (`source_url`, `latitude`, `longitude`, `observed_at`, `description`) | `LocationEventResponse` | Bearer JWT |
| Latest Location | `GET /api/v1/location/me/latest` | — | `LocationEventResponse` | Bearer JWT (Owner) |
| Location History | `GET /api/v1/location/me/history` | Query: `limit` | `LocationEventResponse[]` | Bearer JWT (Owner) |

## 5. OSINT Intelligence
| Feature | Method & Endpoint | Request Schema | Response Schema | Auth Required |
|---|---|---|---|---|
| Create/Run OSINT Job | `POST /api/v1/osint/jobs` | `OsintJobCreateRequest` (`query_type`, `value`, `providers`, `idempotency_key`, `execute_sync`) | `OsintJobResponse` | Bearer JWT |
| Get OSINT Job | `GET /api/v1/osint/jobs/{job_id}` | — | `OsintJobResponse` | Bearer JWT (Owner) |
| Cancel OSINT Job | `POST /api/v1/osint/jobs/{job_id}/cancel` | — | `OsintJobResponse` | Bearer JWT (Owner) |
| List OSINT Jobs *(Gap -> Phase 1)* | `GET /api/v1/osint/jobs` | Query: `limit` | `OsintJobResponse[]` | Bearer JWT (Owner) |

## 6. AI Intelligence
| Feature | Method & Endpoint | Request Schema | Response Schema | Auth Required |
|---|---|---|---|---|
| Ollama Status | `GET /api/v1/ai/status` | — | `{available, base_url, configured_model, model_available}` | Bearer JWT |
| Analyze Findings | `POST /api/v1/ai/analyze` | `AIAnalyzeRequest` (`investigation_id`, `identifiers_analyzed`, `findings`, `location_context`) | `AIAnalysisResult` | Bearer JWT |
| Generate Report | `POST /api/v1/ai/report` | `AIReportRequest` | `AIReportResponse` | Bearer JWT |
| List Reports *(Gap -> Phase 1)* | `GET /api/v1/ai/reports` | Query: `limit` | `AIReportResponse[]` | Bearer JWT (Owner) |
| Evidence Q&A *(Gap -> Phase 5)* | `POST /api/v1/ai/ask` | `AIAskRequest` (`question`, `findings`, `location_context`) | `AIAskResponse` (`answer`, `cited_finding_ids`, `confidence`, `limitations`) | Bearer JWT |
