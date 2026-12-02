# PHASE 2 ASSESSMENT — Intelligence Results Experience

## 1. Existing Implementation Inspection
Inspected:
- `frontend/src/pages/InvestigationResultsPage.tsx`
- `frontend/src/components/intelligence/FindingCard.tsx`
- `frontend/src/pages/InvestigationHistoryPage.tsx`
- `frontend/src/components/intelligence/UniversalSearch.tsx`
- `frontend/src/utils/exportReport.ts`
- `frontend/src/api/types.ts` & `frontend/src/api/investigate.ts`
- `backend/app/api/investigate.py` & `backend/app/models/investigation.py`
- `backend/app/core/findings.py` & `backend/app/services/ai/schemas.py`

## 2. What Is Already Complete
- `FindingCard.tsx` renders `source_name`, `finding_type`, `source_reference` (with safe HTTP link validation), `confidence_level`, `verification_status`, `collected_at`, `observed_at`, `limitations`, and expandable JSON `data`.
- `exportReport.ts` supports client-side JSON and Markdown export.
- `InvestigationResultsPage.tsx` fetches `GET /api/v1/investigate/:id` with React Query, separates AI interpretation from collected evidence, and renders a basic timeline.
- Backend `Investigation` model persists `id`, `owner_user_id`, `input_type`, `status`, `cancelled`, `result_json`, `created_at`, `completed_at`.

## 3. Identified Gaps for Phase 2
1. **Investigation Overview Metadata**: `InvestigateResponse` lacks `input_type`, `enabled_services`, `created_at`, and `completed_at` fields needed by the Overview header. Adding these optional fields to `InvestigateResponse` (populated from `Investigation` record) avoids any fabricated timestamps.
2. **Evidence Explorer Controls**: `InvestigationResultsPage` lacks search, filtering (`finding_type`, `source_name`, `verification_status`), sorting by `collected_at`, `finding_id` display, and copy-to-clipboard for `source_reference`.
3. **Confidence & Verification Distinction**: Needs explicit visual badges for `verified`, `unverified`, `partial` (Inconclusive), `disputed` (Conflicting), and `"Not assessed"` fallback when confidence is absent.
4. **Relationship Explorer**: Missing entity-to-entity graph/list grounded strictly in collected findings with traceable `finding_id` + `source_reference`.
5. **Investigation Timeline Filtering**: Timeline lacks source and event-type filters and verification status badges.
6. **AI Analysis Panel**: Needs explicit unavailable state when Ollama is offline, plus structured sections (Executive Summary, Important Findings, Correlations, Contradictions, Evidence Limitations, Recommended Verification Steps).
7. **PDF Export**: `exportReport.ts` lacks PDF generation (`jspdf`).
8. **Investigation History Filtering & Pagination**: `GET /api/v1/investigate` lacks `offset`, `status`, and `input_type` query parameters; `InvestigationHistoryPage.tsx` lacks search, status/date filters, and pagination controls.
9. **Automated Frontend Tests**: `frontend/` currently has no Vitest / React Testing Library suite.
