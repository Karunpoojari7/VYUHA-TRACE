# PHASE 4 INVESTIGATION WORKFLOW — VYUHA TRACE

```text
User Request (POST /api/v1/investigate)
  │
  ├─► 1. Authenticate user (JWT) & check idempotency_key
  ├─► 2. Validate & normalize input_type + value
  ├─► 3. Determine applicable services & check location consent
  ├─► 4. Persist Investigation (status: "pending" / "queued")
  │
  ├─── [execute_sync=true] ──────────────────► Run orchestration in-process
  └─── [execute_sync=false] ─────────────────► Dispatch Celery task (investigate.run_investigation)
                                                │
  ┌─────────────────────────────────────────────┘
  ▼
Service Orchestration (Independent Failure Isolation)
  ├─► Identity Service  (phone, email, username, ip, imei)  -> service_statuses["identity"]
  ├─► OSINT Service     (domain, username, email, ip)       -> service_statuses["osint"]
  ├─► Location Service  (ip geoip or consented GPS only)    -> service_statuses["location"]
  │
  ▼
Aggregation & Deterministic Correlation (backend/app/core/correlation.py)
  ├─► Tag all primary findings with service_origin & investigation_id
  ├─► Generate derived_conclusion findings with supporting_finding_ids
  │
  ▼
AI Orchestration (only after primary findings & correlations exist)
  ├─► Synthesize summary, contradictions, limitations (Ollama or deterministic fallback)
  │
  ▼
Final Status Resolution
  ├─► cancelled (if cancelled before completion)
  ├─► failed (if all requested services failed)
  ├─► partially_completed (if >=1 service succeeded and >=1 failed)
  └─► completed (if all applicable services succeeded)
```
