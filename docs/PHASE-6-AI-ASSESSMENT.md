# PHASE 6 AI ASSESSMENT — Advanced AI Intelligence Engine

## 1. Existing AI Implementation Inspected
- `backend/app/services/ai/ollama_client.py`: Concrete HTTP client for `/api/tags` and `/api/generate` (`format: "json"`, `temperature: 0.1`, graceful `None` fallback).
- `backend/app/services/ai/analysis.py`: Deterministic baseline summary, `<UNTRUSTED_OSINT_DATA>` delimiter wrapping, prompt-injection marker regex, confidence capping against underlying evidence, and unsupported-claim rejection.
- `backend/app/services/ai/reporting.py`: Builds `AIReportResponse` and persists `AIReport` in PostgreSQL.
- `backend/app/core/correlation.py`: Deterministic cross-service correlations (`derived_conclusion`).
- `frontend/src/pages/AiPage.tsx`: Displays Ollama status, analyzes JSON findings, generates and lists saved reports.

## 2. Identified Gaps for Phase 6
1. **AI Provider Abstraction**: No `BaseAIProvider` interface decoupling `AIService` from `OllamaClient`.
2. **Explainable Evidence Quality Assessment**: Missing structured quality breakdown explaining verification coverage, corroboration, timestamp availability, conflicts, and explicit `"Insufficient evidence — confidence cannot be assessed"` state.
3. **Natural-Language Investigation Q&A (`POST /api/v1/ai/ask`)**: No endpoint allowing users to ask natural-language questions grounded strictly in an authorized investigation's collected evidence.
4. **AI Page Investigation Selector & Q&A UI**: `AiPage.tsx` requires manual JSON pasting instead of letting users select an existing investigation and ask evidence-grounded questions.
5. **Hardware-Aware Context Limits**: Need explicit context-size truncation for local 6GB VRAM / 16GB RAM hardware (e.g., RTX 3050).
