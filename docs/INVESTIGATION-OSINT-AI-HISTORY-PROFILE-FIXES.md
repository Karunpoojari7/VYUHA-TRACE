# VYUHA TRACE — Investigation, OSINT Report, Ollama AI, History & Profile Fixes

## 1. Universal Intelligence Search HTTP 422 Root Cause & Fix
- **Root Cause**: `HomeScreen._runUnifiedSearch()` (`mobile/lib/features/home/presentation/home_screen.dart`) sent `'input_value'`, `'execution_mode': 'sync'`, and `{'include_ai': true, 'include_osint': true}`, whereas FastAPI `InvestigateRequest` (`backend/app/api/investigate.py`) requires `'value'` (`min_length=2, max_length=255`), `'execute_sync'`, and `InvestigateOptions` (`include_public_sources`, `include_authorized_location`, `generate_ai_report`). Missing `'value'` triggered HTTP 422.
- **Fix**:
  - Updated `HomeScreen` to send `'value'`, `'execute_sync': true`, and the exact `InvestigateOptions` keys.
  - Added `imei` to the Target Type selector (`domain`, `email`, `phone`, `ip`, `username`, `imei`).
  - Added client-side phone (7–15 digits) and email format validation plus a friendly `"Investigation could not be started"` error card without exposing raw server internals.

---

## 2. OSINT Intelligence Report UI (`mobile/lib/core/widgets/osint_report_view.dart`)
- Replaced raw-JSON-first output in `OsintScreen` and `InvestigationResultsScreen` with `OsintReportView`:
  - **A. Investigation Summary**: Title, target type, masked target, ID, status badge, timestamps, and summary.
  - **B. Key Findings**: Readable cards with source, what was identified, why it matters, evidence classification, confidence badge, and observation timestamp.
  - **C. Identified Information**: Structured key-value table extracted from `finding.data`.
  - **D. Evidence & Sources**: Source, type, reference, verification status, and collection timestamp.
  - **E. Investigation Limitations**: Contextual limitations without fabricated claims.
  - **F. Report Actions**: Copy Summary, Share Report dialog, and collapsed-by-default `Raw Technical Response`.

---

## 3. Ollama Local AI Integration & Verification
- **Hardware & Disk**: 15.69 GB RAM, NVIDIA GeForce RTX 3050 6GB Laptop GPU (`5.0 GiB` available VRAM), `42.35 GB` free on `C:`.
- **Model Selected**: `qwen3:4b` (`4.0B`, `Q4_K_M`, `2.50 GB`) — already installed locally and fits comfortably inside 6 GB VRAM.
- **Configuration**:
  - Started `ollama serve` bound to `0.0.0.0:11434` so Docker's `host.docker.internal:11434` reaches it.
  - Updated `.env` `OLLAMA_MODEL=qwen3:4b` and added `"think": False` to `OllamaClient.generate_json()` (`backend/app/services/ai/ollama_client.py`) for fast JSON responses.
  - Updated `AIService.ask()` (`backend/app/services/ai/service.py`) to load findings from both `Investigation` and standalone `OsintJob` records (enforcing owner isolation).
- **Verified Live**:
  - `GET /api/v1/ai/status`: `available=True`, `configured_model=qwen3:4b`, `model_available=True`.
  - `POST /api/v1/ai/ask` (on live OSINT job): `ollama_used=True`, `model_name=qwen3:4b`, `cited_finding_ids` populated (`answer_len=259`, `~3.88s` inference).
- **Flutter AI Screen** (`mobile/lib/features/ai/presentation/ai_screen.dart`): Displays Ollama online/offline + `model_available` state, clearly distinguishes `Ollama AI Analysis` from `Deterministic Evidence-Grounded Fallback`, and shows cited finding IDs and unverified hypotheses.

---

## 4. Investigation History Persistence Root Cause & Fix
- **Root Cause**: `POST /api/v1/osint/jobs` persisted to `osint_jobs`, while `GET /api/v1/investigate` only queried `investigations`, causing OSINT jobs to be absent from Investigation History.
- **Fix** (`backend/app/api/investigate.py` — zero DB migration required):
  - `GET /api/v1/investigate` now merges owner-scoped `Investigation` and `OsintJob` records with `service`, `status`, `input_type`, `sort` (`newest`/`oldest`), `finding_count`, and masked `target_preview`.
  - `GET /api/v1/investigate/{investigation_id}` resolves both unified investigations and standalone OSINT jobs (with owner isolation returning `404` for unauthorized users).
- **Flutter History Screen** (`mobile/lib/features/investigations/presentation/investigation_history_screen.dart`): Added search, service filter chips (`All`, `Unified`, `OSINT`), status filter chips, newest/oldest sort toggle, finding counts, and tap-to-open `InvestigationResultsScreen`.

---

## 5. Profile & Account Experience (`mobile/lib/features/settings/presentation/settings_screen.dart`)
- Upgraded to **Profile & Account** with Profile Header (avatar initials, username, email, role & status badges), Account Information, Security & Active Sessions (`GET /auth/sessions` + `DELETE /auth/sessions/{id}` revocation), Privacy & Permissions (live location permission status), Application Information (branding, version, live Ollama status), and Sign Out confirmation dialog.

---

## 6. Files Modified & Created
- **Backend**: `.env`, `backend/app/api/investigate.py`, `backend/app/services/ai/ollama_client.py`, `backend/app/services/ai/service.py`, `backend/tests/integration/test_list_endpoints.py`, `backend/tests/test_investigation_history_and_osint.py`
- **Mobile**: `mobile/lib/shared/models/api_models.dart`, `mobile/lib/core/widgets/osint_report_view.dart`, `mobile/lib/features/home/presentation/home_screen.dart`, `mobile/lib/features/osint/presentation/osint_screen.dart`, `mobile/lib/features/investigations/presentation/{investigation_history_screen.dart,investigation_results_screen.dart}`, `mobile/lib/features/ai/presentation/ai_screen.dart`, `mobile/lib/features/settings/presentation/settings_screen.dart`, `mobile/test/phase_features_test.dart`
- **Docs**: `docs/INVESTIGATION-OSINT-AI-HISTORY-PROFILE-FIXES.md`

---

## 7. Verification & Physical Device Status
- **Backend pytest** (`pytest tests/ -q`): **71 passed** (0 failures).
- **Flutter**: `dart format lib test` passed (`35 files`); `flutter analyze` **0 errors, 0 warnings**; `flutter test` **13/13 passed**.
- **APK**: `D:\VYUHA TRACE\mobile\build\app\outputs\flutter-apk\app-debug.apk` (**`174.91 MB`**) built with `API_BASE_URL=http://127.0.0.1:8000/api/v1`.
- **Physical Android Phone (`10BE6D23SY000JR`, `V2338`)**: Installed via `adb install -r` (`Success`) with `adb reverse tcp:8000 tcp:8000` active and `com.vyuhatrace.mobile` launched on the device. Interactive phone UI taps for the new Home/OSINT/History/AI/Profile screens are ready for you to exercise on the phone; backend + Ollama + Flutter integration are verified.
