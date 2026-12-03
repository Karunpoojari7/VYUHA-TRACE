# VYUHA TRACE — Deployment & APK Distribution Readiness Report

## 1. Executive Summary
VYUHA TRACE is configured for **laptop-hosted FastAPI backend** operation with **GitHub Releases Android APK distribution**. No cloud backend deployment is required or configured.

---

## 2. Inspection Findings
- **Repository & Remote**: `origin` points to `https://github.com/Karunpoojari7/VYUHA-TRACE.git` (`main`, SHA-256 object format).
- **Backend Port Bindings** (`infrastructure/docker-compose.yml`):
  - `vyuha-backend`: `127.0.0.1:8000:8000` (localhost-only)
  - `vyuha-postgres`, `vyuha-redis`, `vyuha-celery-worker`: `internal_net` only (no host ports exposed)
- **Mobile API Configuration** (`mobile/lib/core/config/app_config.dart`, `dio_client.dart`):
  - Uses `--dart-define=API_BASE_URL=...` (default `http://10.0.2.2:8000/api/v1`)
  - Enforces HTTPS for all non-local hosts via `AppConfig.validateTransportSecurity()`
  - Single-flight 401 refresh-token rotation preserved in `DioClient`
- **Android Network Security** (`mobile/android/app/src/main/res/xml/network_security_config.xml`):
  - `cleartextTrafficPermitted="false"` by default; cleartext permitted strictly for `10.0.2.2`, `localhost`, `127.0.0.1`
- **Sensitive Files Check**:
  - `docs/.env` is **not** tracked in Git (excluded by `.gitignore`).
  - Note: `frontend/vyuha-investigation-inv-test-1.pdf` (a Phase 2 test export artifact) is currently tracked in Git; consider removing it from Git tracking in a future cleanup commit if unwanted.

---

## 3. Changes Prepared (Uncommitted, Awaiting Approval)
1. **Release Signing Configuration** (`mobile/android/app/build.gradle.kts`):
   - Replaced debug-key fallback in `buildTypes.release` with `signingConfigs.findByName("release")` loaded from `android/key.properties` or `VYUHATRACE_KEYSTORE_*` environment variables.
2. **Git Ignore Hardening** (`.gitignore`):
   - Added `key.properties`, `*.jks`, `*.keystore`, `*.p12` exclusions.
3. **GitHub Actions Release Workflow** (`.github/workflows/android-release.yml`):
   - Automated signed release APK build + `SHA256SUMS.txt` + GitHub Release creation on `v*.*.*` tag push (requires `https://` `API_BASE_URL` and signing secrets).
4. **Documentation**:
   - `docs/mobile-installation.md`
   - `docs/local-backend-access.md`
   - `docs/github-apk-releases.md`
   - `docs/security-and-distribution.md`

---

## 4. What Still Requires Your Approval / Action
1. **Commit & Push**: Review the new/modified files above and approve committing & pushing them to `origin/main` (following the 2-files-per-commit rule).
2. **Release Keystore Generation**: Generate your private `.jks` release keystore outside the repo (`keytool -genkey ...`).
3. **GitHub Actions Secrets**: Add `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`, and `API_BASE_URL` (`https://...`) in GitHub repository settings.
4. **Remote HTTPS Endpoint**: Configure Tailscale Serve (or a local HTTPS reverse proxy) on your laptop for remote/Wi-Fi mobile access, then provide the real `https://` URL before building/releasing a production APK.
5. **Version Tagging**: Push an approved tag (e.g., `v1.0.0`) when ready to publish the first GitHub Release.
