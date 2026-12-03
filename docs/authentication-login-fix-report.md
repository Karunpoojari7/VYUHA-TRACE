# VYUHA TRACE — Authentication & Sign-In Navigation Fix Report

## 1. Root Cause
In `mobile/lib/app/router.dart`, `routerProvider` called `ref.watch(authProvider)` directly inside the `Provider<GoRouter>` body:
- Every `AuthState` transition (`isLoading: true` -> `isLoading: false` / `error` / `authenticated`) caused Riverpod to dispose and recreate `GoRouter` with `initialLocation: '/login'`.
- Recreating `GoRouter` unmounted and remounted `LoginScreen`, which wiped `_error` on failed login/network errors and left `mounted == false` in `_LoginScreenState._submit()`.
- As a result, tapping **Sign in** appeared to do nothing and stayed on `/login` without displaying an error or navigating cleanly.

Secondary issues identified:
- `ApiException.fromDio` (`mobile/lib/core/errors/api_error.dart`) did not format `DioExceptionType.connectionError`, timeouts, or FastAPI `422` list `detail` responses into clear user-facing messages.
- `AuthNotifier._bootstrap()` (`mobile/lib/features/authentication/presentation/auth_provider.dart`) called `/auth/me` even when no tokens were stored, and `AuthState` did not separate initialization (`isInitialized`) from active sign-in (`isLoading`).

---

## 2. Files Changed
- `mobile/lib/app/router.dart`: Replaced `ref.watch(authProvider)` with a single persistent `GoRouter` driven by `_AuthRouterRefreshNotifier` (`refreshListenable`) and `ref.read(authProvider)` inside `redirect`.
- `mobile/lib/core/errors/api_error.dart`: Added clear handling for `connectionTimeout`/`sendTimeout`/`receiveTimeout`, `connectionError`, and FastAPI `422` `List` validation errors.
- `mobile/lib/features/authentication/data/auth_repository.dart`: Added `hasStoredSession()` and safe debug diagnostics (`kDebugMode` only; never logs passwords or tokens).
- `mobile/lib/features/authentication/presentation/auth_provider.dart`: Added `isInitialized` to `AuthState`, skipped `/auth/me` on bootstrap when no stored session exists, cleared invalid sessions on bootstrap failure, and added `_loginInFlight` duplicate-request protection.
- `mobile/lib/features/authentication/presentation/login_screen.dart`: Added empty-field validation, duplicate-tap guard, keyboard submit (`TextInputAction.done`), fallback `auth.error` display, and safe debug logs.
- `mobile/test/auth_login_flow_test.dart`: Added 4 widget integration tests covering valid login -> `/home` + token storage, invalid credentials error display, unreachable backend error display, and persisted session -> `/home` -> logout -> `/login`.

---

## 3. Tests & Verification Results
- **Flutter Static Analysis** (`flutter analyze`): **0 errors, 0 warnings** (`21 issues found` — all `info` deprecation notices).
- **Flutter Tests** (`flutter test`): **8/8 passed**:
  - `api_models_test.dart` (2 tests)
  - `finding_card_widget_test.dart` (1 test)
  - `token_storage_test.dart` (1 test)
  - `auth_login_flow_test.dart` (4 tests)
- **Backend Auth Tests** (`pytest tests/ -k "auth" -q` in `backend/`): **8 passed** (61 deselected).
- **Local Backend Connectivity**:
  - `GET http://127.0.0.1:8000/health` -> **HTTP 200** (`{"status":"healthy","service":"VYUHA TRACE","version":"0.1.0","environment":"development"}`).
  - `POST http://127.0.0.1:8000/api/v1/auth/login` (invalid credential probe) -> **HTTP 401**.
- **Debug APK Rebuild** (`flutter build apk --debug --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1`):
  - Built `mobile/build/app/outputs/flutter-apk/app-debug.apk` (**`183,314,512` bytes / `174.82 MB`**).
- **Physical Android Phone Verification**:
  - **Not yet tested on physical hardware**: `adb devices -l` returned no connected Android device (`List of devices attached` empty).
