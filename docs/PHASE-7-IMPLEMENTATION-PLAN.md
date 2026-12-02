# PHASE 7 IMPLEMENTATION PLAN — Flutter Mobile

1. **Scaffold `mobile/` project**: `pubspec.yaml`, `analysis_options.yaml`, `android/app/src/main/AndroidManifest.xml`, `ios/Runner/Info.plist`, `main.dart`, `app/app.dart`, `app/theme/app_theme.dart`.
2. **Core Infrastructure**:
   - `AppConfig` (configurable `API_BASE_URL`, HTTPS enforcement check for non-local builds)
   - `TokenStorage` (`flutter_secure_storage` with `EncryptedSharedPreferences`)
   - `DioClient` (Bearer injection + single-flight 401 refresh-token rotation + no sensitive body logging)
   - Shared `api_models.dart` (`IntelligenceFinding`, `InvestigateResponse`, `LocationEventModel`, `ConsentModel`, `AIAskResponse`, etc.)
3. **Authentication & Navigation**: `LoginScreen`, `RegisterScreen`, `AuthNotifier` (Riverpod), `GoRouter` with protected-route redirects.
4. **Screens & Features**:
   - `HomeScreen` (Universal search + 4 service cards + recent investigations)
   - `IdentityScreen` (Phone, Email, Username, IP, IMEI)
   - `LocationScreen` (Device registration, runtime permission & consent explanation, start/stop foreground sharing, GPS sync via `geolocator`, `flutter_map` visualization, location history, consent revocation)
   - `OsintScreen` (Job submission, status polling, cancel)
   - `AiScreen` (Ollama status, investigation selector, natural-language Q&A, unverified hypothesis warnings)
   - `InvestigationHistoryScreen` & `InvestigationResultsScreen` (expandable `FindingCard`, AI separation, `flutter_map`)
   - `SettingsScreen` (Profile, active sessions, consent revocation, logout)
5. **Tests & Documentation**:
   - Unit & widget tests under `mobile/test/`
   - Documentation (`docs/flutter-installation.md`, `docs/android-permissions.md`, `docs/mobile-security.md`)
   - `PHASE-7-IMPLEMENTATION-REPORT.md`, `PHASE-7-VERIFICATION.md`, `PHASE-7-KNOWN-LIMITATIONS.md`.
