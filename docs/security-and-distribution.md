# VYUHA TRACE — Security and Distribution Policy

## 1. Public Repository Hygiene
The public GitHub repository (`https://github.com/Karunpoojari7/VYUHA-TRACE`) must **never** contain:
- `.env` files, database passwords, Redis passwords, JWT secrets, encryption keys, or HMAC keys
- Android release keystores (`*.jks`, `*.keystore`, `*.p12`) or `key.properties`
- Raw investigation data, private location histories, or database dumps (`*.db`, `*.sqlite`, `*.sql` dumps)
- Build artifacts (`*.apk`, `*.aab`, `mobile/build/`, `node_modules/`)

Verified `.gitignore` rules enforce these exclusions at the repository root.

---

## 2. Mobile Transport Security
- **HTTPS Enforced**: `mobile/lib/core/config/app_config.dart` (`AppConfig.validateTransportSecurity()`) throws a `StateError` if `API_BASE_URL` is non-local and does not use `https://`.
- **Android Network Security Config**: `mobile/android/app/src/main/res/xml/network_security_config.xml` sets `<base-config cleartextTrafficPermitted="false" />` and allows cleartext HTTP **only** for `10.0.2.2`, `localhost`, and `127.0.0.1`.
- **No Embedded Credentials**: Backend credentials, JWT secrets, and API keys are never embedded in the APK. User sessions use runtime login with JWT access/refresh tokens stored in Android Keystore-backed `flutter_secure_storage`.

---

## 3. Laptop-Hosted Backend Isolation
- `infrastructure/docker-compose.yml` binds only `vyuha-backend` to `127.0.0.1:8000:8000`.
- `vyuha-postgres`, `vyuha-redis`, and `vyuha-celery-worker` are isolated on `internal_net` with no host ports published.
- Remote mobile access must use an authenticated private VPN + HTTPS termination (such as Tailscale Serve) rather than exposing port `8000` directly to the public internet.

---

## 4. APK Release Integrity
- Debug APKs (`app-debug.apk`) are strictly for local development and must never be distributed.
- Release APKs must be signed with a private release keystore outside Git, built with an explicit `https://` `API_BASE_URL`, and distributed alongside `SHA256SUMS.txt` on GitHub Releases.
