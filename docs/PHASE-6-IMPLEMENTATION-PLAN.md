# PHASE 6 IMPLEMENTATION PLAN

1. **Create `BaseAIProvider`** (`backend/app/services/ai/provider.py`) and update `OllamaClient` (`ollama_client.py`) to implement it with context-size limits.
2. **Create Evidence Quality Engine** (`backend/app/services/ai/quality.py`) with explainable factors and explicit unassessable state.
3. **Implement `POST /api/v1/ai/ask`** (`schemas.py`, `analysis.py`, `service.py`, `router.py`) with two-user authorization checks, prompt-injection defense, deterministic Q&A fallback, and hypothesis separation.
4. **Upgrade `AiPage.tsx`** (`frontend/src/pages/AiPage.tsx`, `src/api/ai.ts`, `src/api/types.ts`) with investigation selector, natural-language Q&A, evidence quality factors, and hypothesis separation.
5. **Test & Verify**: Add `backend/tests/unit/test_phase6_advanced_ai.py` and `frontend/src/test/phase6Ai.test.tsx`; run `pytest`, `typecheck`, `vitest`, and `vite build`; write Phase 6 reports.
