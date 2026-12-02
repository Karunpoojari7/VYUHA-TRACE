# Mobile Security Architecture — VYUHA TRACE

- **Secure Token Storage**: `flutter_secure_storage` configured with `AndroidOptions(encryptedSharedPreferences: true)` (Android Keystore) and iOS Keychain.
- **Transport Security**: `network_security_config.xml` sets `cleartextTrafficPermitted="false"` globally, permitting HTTP only for local emulator/host development (`10.0.2.2`, `localhost`, `127.0.0.1`). `AppConfig.validateTransportSecurity()` enforces HTTPS for all non-local endpoints.
- **Single-Flight Refresh Rotation**: `DioClient` queues concurrent `401` responses behind one `/auth/refresh` call and clears all tokens on refresh failure.
- **No Covert Tracking**: Location streaming only starts after explicit consent dialog confirmation, backend consent creation, and backend session creation, and immediately halts on `403` or consent revocation.
