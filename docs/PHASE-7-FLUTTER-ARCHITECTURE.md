# PHASE 7 FLUTTER ARCHITECTURE — VYUHA TRACE Mobile

## 1. Technology Stack (`mobile/pubspec.yaml`)
- **Framework**: Flutter (Dart `>=3.4.0 <4.0.0`)
- **State Management**: `flutter_riverpod` (`^2.6.1`)
- **Navigation**: `go_router` (`^14.6.2`) with auth-guarded redirects
- **Networking**: `dio` (`^5.7.0`) with single-flight 401 refresh-token rotation interceptor
- **Secure Storage**: `flutter_secure_storage` (`^9.2.2`) using Android Keystore (`EncryptedSharedPreferences`) and iOS Keychain
- **Location**: `geolocator` (`^13.0.2`) + `permission_handler` (`^11.3.1`)
- **Mapping**: `flutter_map` (`^7.0.2`) + `latlong2` (`^0.9.1`) with OpenStreetMap tiles & attribution
- **Icons & Utilities**: `intl` (`^0.19.0`)

## 2. Feature-Based Directory Structure
```text
mobile/
  pubspec.yaml
  analysis_options.yaml
  android/
    app/src/main/
      AndroidManifest.xml        # Foreground location service, permissions, cleartext disabled in release
      kotlin/com/vyuhatrace/mobile/MainActivity.kt
  ios/
    Runner/Info.plist            # NSLocationWhenInUseUsageDescription & Always usage explanation
  lib/
    main.dart
    app/
      app.dart
      router.dart
      theme/app_theme.dart
    core/
      config/app_config.dart     # Base URL (10.0.2.2:8000 for Android emulator, HTTPS in prod)
      network/dio_client.dart    # Dio + JWT + single-flight refresh rotation
      storage/token_storage.dart # flutter_secure_storage wrapper
      errors/api_error.dart
      widgets/status_badge.dart
      widgets/finding_card.dart
    features/
      authentication/
      home/
      identity/
      location/
      osint/
      ai/
      investigations/
      settings/
    shared/
      models/api_models.dart
      providers/app_providers.dart
  test/
    api_models_test.dart
    token_storage_test.dart
    location_consent_test.dart
```
