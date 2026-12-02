# VYUHA TRACE — Android Mobile Installation Guide

This guide covers installing and verifying the VYUHA TRACE Android application (`com.vyuhatrace.mobile`) built from `<repo-root>\mobile`.

---

## 1. Prerequisites
- **Android device** (Android 7.0+ / API 24+ recommended) or **Android Emulator**
- **ADB** (`platform-tools` in `C:\Users\<User>\AppData\Local\Android\Sdk\platform-tools\adb.exe`)
- **Backend running** on your Windows laptop (see [local-backend-access.md](local-backend-access.md))

---

## 2. Installing from GitHub Releases (Authorized Users)
1. Download the signed release APK (`vyuha-trace-vX.Y.Z.apk`) and `SHA256SUMS.txt` from the **GitHub Releases** page of `https://github.com/Karunpoojari7/VYUHA-TRACE`.
2. Verify the SHA-256 checksum on Windows PowerShell before installing:
   ```powershell
   Get-FileHash -Algorithm SHA256 .\vyuha-trace-v1.0.0.apk
   Get-Content .\SHA256SUMS.txt
   ```
3. Confirm the two hashes match exactly.
4. Install onto an attached Android device via ADB:
   ```powershell
   adb devices
   adb install -r .\vyuha-trace-v1.0.0.apk
   ```
   Or transfer the verified APK to the device and enable **Install unknown apps** only for the file manager/browser used, then disable that permission afterward.

---

## 3. Installing Locally Built Debug APK (Development Only)
> **Warning**: Never distribute `app-debug.apk` to external users.

```powershell
Set-Location "<repo-root>\mobile"
$env:Path = "C:\src\flutter\bin;$env:Path"
$env:JAVA_TOOL_OPTIONS = "-Djava.net.preferIPv4Stack=true"
flutter build apk --debug
adb install -r "<repo-root>\mobile\build\app\outputs\flutter-apk\app-debug.apk"
```

### Physical Device over USB (`adb reverse`)
When testing a debug build on a physical phone connected via USB:
```powershell
adb reverse tcp:8000 tcp:8000
```
Build the debug APK with `localhost` so the phone tunnels `127.0.0.1:8000` over USB to your laptop:
```powershell
flutter build apk --debug --dart-define=API_BASE_URL=http://localhost:8000/api/v1
```

---

## 4. First-Launch & Permissions Checklist
- Sign in with your VYUHA TRACE account credentials (JWT access + refresh tokens are stored in Android Keystore-backed `flutter_secure_storage`).
- Location sharing (`ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION`, `ACCESS_BACKGROUND_LOCATION`, `FOREGROUND_SERVICE_LOCATION`) is **opt-in** and requires explicit consent inside the Location screen.
- Ensure your laptop backend is reachable over the configured endpoint (`https://` for all non-local endpoints; `AppConfig.validateTransportSecurity()` blocks non-HTTPS remote URLs).
