# VYUHA TRACE — Mobile Authentication, Connectivity & APK Update Report

## 1. Root Causes Identified
1. **Why Sign-In appeared to do nothing**:
   - In `mobile/lib/app/router.dart`, `routerProvider` previously used `ref.watch(authProvider)` directly, disposing and recreating `GoRouter` (with `initialLocation: '/login'`) on every `AuthState` change (`isLoading` / `error` / `authenticated`). That unmounted `LoginScreen`, wiped `_error`, and invalidated `_submit()`'s `mounted` check.
   - `ApiException.fromDio` (`mobile/lib/core/errors/api_error.dart`) did not format `DioExceptionType.connectionError`, timeouts, or FastAPI `422` `List` `detail` responses cleanly.
2. **Why Create Account appeared to fail / confuse**:
   - `RegisterScreen` lacked client-side email/username regex validation (`^[a-zA-Z0-9_.-]{3,64}$`), did not show a confirmation message after successful `201 Created`, and suffered from the same `GoRouter` rebuild / `connectionError` swallowing when unreachable.
3. **Why the previously installed APK could not reach the laptop backend**:
   - Local code edits and GitHub pushes do not update an already-installed APK on the phone.
   - A USB-built APK using `API_BASE_URL=http://127.0.0.1:8000/api/v1` requires an active `adb reverse tcp:8000 tcp:8000` tunnel while connected over USB.

---

## 2. Backend & API Verification
- **Docker Compose Services** (`docker compose -f infrastructure/docker-compose.yml --env-file .env ps`):
  - `vyuha-backend`: `Up (healthy)` (`127.0.0.1:8000->8000/tcp`)
  - `vyuha-postgres`: `Up (healthy)` (Alembic migration `dc86392a786b (head)`)
  - `vyuha-redis`: `Up (healthy)`
  - `vyuha-celery-worker`: `Up (healthy)`
- **Health Endpoint**: `GET http://127.0.0.1:8000/health` -> **HTTP 200** (`VYUHA TRACE v0.1.0`).
- **Live Auth Smoke Test** (`http://127.0.0.1:8000/api/v1`):
  - `POST /api/v1/auth/register` -> `201 Created` (`role=PUBLIC_USER`, `status=active`)
  - `POST /api/v1/auth/login` -> `200 OK` (`token_type=bearer`, `expires_in=900`, access + refresh tokens issued)
  - `GET /api/v1/auth/me` -> `200 OK`
  - `POST /api/v1/auth/refresh` -> `200 OK` (refresh token rotated)
  - `POST /api/v1/auth/logout` -> `200 OK`

---

## 3. Physical Phone & APK Verification
- **ADB Device**: `10BE6D23SY000JR` (`V2338`, `device` authorized).
- **ADB Reverse**: `UsbFfs tcp:8000 tcp:8000` active.
- **API_BASE_URL Embedded**: `http://127.0.0.1:8000/api/v1`.
- **APK Built & Installed**: `D:\VYUHA TRACE\mobile\build\app\outputs\flutter-apk\app-debug.apk` (`174.86 MB`), installed via `adb install -r` (`Success`) and launched on the phone (`com.vyuhatrace.mobile`).
- **Interactive Login & Persisted Session Verified on Physical Phone (`adb logcat`)**:
  - Live login on device `10BE6D23SY000JR`: `POST http://127.0.0.1:8000/api/v1/auth/login` -> `HTTP status received: 200` -> `Token storage succeeded` -> `Authentication result: success (role=PUBLIC_USER)` -> `[Router] Authenticated user -> /home`.
  - App relaunch after `adb install -r` of the updated APK: `[Auth] Restored persisted session -> /home` -> `[Router] Initialization complete -> /home`.

---

## 4. Files Created & Modified
- `mobile/lib/app/router.dart`
- `mobile/lib/core/errors/api_error.dart`
- `mobile/lib/features/authentication/data/auth_repository.dart`
- `mobile/lib/features/authentication/presentation/auth_provider.dart`
- `mobile/lib/features/authentication/presentation/login_screen.dart`
- `mobile/lib/features/authentication/presentation/register_screen.dart`
- `mobile/test/auth_login_flow_test.dart`
- `docs/MOBILE-APK-UPDATE-WORKFLOW.md`
- `scripts/update-mobile-local.ps1`
- `docs/MOBILE-AUTHENTICATION-AND-CONNECTIVITY-REPORT.md`

---

## 5. Tests Passed
- `dart format lib test`: **Passed** (`33 files`).
- `flutter analyze`: **0 errors, 0 warnings**.
- `flutter test`: **10/10 tests passed** (including `Create Account validates input, handles duplicate email, and succeeds`, `Sign In navigates to /home`, `Invalid credentials`, `Backend unreachable`, and `Persisted session & logout`).
- Backend auth tests (`pytest tests/ -k "auth" -q`): **8 passed** (61 deselected).
