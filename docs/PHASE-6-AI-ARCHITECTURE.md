# PHASE 6 AI ARCHITECTURE — VYUHA TRACE

## 1. Provider Abstraction (`backend/app/services/ai/provider.py`)
`BaseAIProvider` defines a clean contract (`provider_name`, `model_name`, `check_status()`, `generate_json(...)`). `OllamaClient` implements `BaseAIProvider` with configurable `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT_SECONDS`, and context truncation (`max_context_chars=12000`) suitable for local 6GB VRAM GPUs (RTX 3050) running 3B–8B quantized models.

## 2. Three-Layer Evidence Separation
1. **Direct Observations** (`directly_observed_fact`, `provider_reported_info`): Primary collected data.
2. **Deterministic Correlations** (`derived_conclusion` from `correlation.py`): Rule-based cross-service links with `supporting_finding_ids`.
3. **AI-Generated Interpretations & Hypotheses** (`AIAnalysisResult`, `AIAskResponse`): Secondary synthesis that can never upgrade confidence, invent coordinates/identities, or trigger new OSINT collection.

## 3. Natural-Language Q&A Pipeline (`POST /api/v1/ai/ask`)
1. Authenticate user & verify ownership if `investigation_id` is supplied (`404` for non-owners).
2. Load authorized investigation findings (if `findings` not explicitly passed).
3. Run deterministic `assess_evidence_quality(findings)` (explains factors; reports unassessable when empty).
4. Sanitize question + findings against prompt injection and wrap findings in `<UNTRUSTED_OSINT_DATA>`.
5. Query `BaseAIProvider.generate_json(...)` if available; otherwise execute deterministic evidence-grounded Q&A fallback.
6. Validate all `cited_finding_ids` against input finding IDs and separate `unverified_hypotheses`.
