# Android Permissions & Foreground Location Service

Declared in `mobile/android/app/src/main/AndroidManifest.xml`:
- `INTERNET`: Required for API communication.
- `ACCESS_COARSE_LOCATION` & `ACCESS_FINE_LOCATION`: Requested at runtime only after the user reviews and accepts the in-app **Explicit Location Consent** dialog.
- `ACCESS_BACKGROUND_LOCATION`, `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_LOCATION`, `POST_NOTIFICATIONS`: Used strictly during active, user-initiated sharing sessions with a persistent user-visible notification (`VYUHA TRACE Location Sharing Active`).
- `android:allowBackup="false"`: Prevents unencrypted ADB/cloud backup of app data.
