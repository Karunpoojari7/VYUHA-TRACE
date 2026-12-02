# PHASE 7 API INTEGRATION MATRIX — Flutter Mobile

| Mobile Feature | Backend Endpoint | Request / Payload | Auth |
|---|---|---|---|
| Register / Login / Refresh / Logout | `POST /auth/{register,login,refresh,logout}` | `email`, `username`, `password`, `refresh_token` | Public / Bearer |
| Profile & Sessions | `GET /auth/me`, `GET /auth/sessions`, `DELETE /auth/sessions/{id}` | — | Bearer JWT |
| Universal Search & History | `POST /investigate`, `GET /investigate`, `GET /investigate/{id}`, `POST /investigate/{id}/cancel` | `InvestigateRequest` | Bearer JWT |
| Identity Intelligence | `POST /identity/{phone,email,username,ip,imei}` | Identifier JSON | Bearer JWT |
| Location Device & Consent | `GET/POST /location/devices`, `GET/POST /location/consent`, `DELETE /location/consent/{id}` | `DeviceRegisterRequest`, `ConsentCreateRequest` | Bearer JWT |
| Location Sharing & GPS | `GET/POST /location/sessions`, `POST /location/sessions/{id}/stop`, `POST /location/gps`, `GET /location/me/{latest,history}` | `GPSIngestRequest` | Bearer JWT + Active Consent |
| IP Geolocation & Evidence | `POST /location/ip`, `POST /location/evidence` | `ip_address` / `PublicLocationEvidenceRequest` | Bearer JWT |
| OSINT Jobs | `GET/POST /osint/jobs`, `GET /osint/jobs/{id}`, `POST /osint/jobs/{id}/cancel` | `OsintJobCreateRequest` | Bearer JWT |
| AI Status, Q&A, Reports | `GET /ai/status`, `POST /ai/{analyze,report,ask}`, `GET /ai/reports` | `AIAskRequest`, `AIReportRequest` | Bearer JWT |
