# VYUHA TRACE — Mobile APK Update Workflow

## Why Code Changes Don't Automatically Reach Your Installed Phone App

1. **Editing local Flutter source** (`D:\VYUHA TRACE\mobile\lib\...`) only updates source files on your laptop. The compiled `.apk` already installed on your Android phone does not change.
2. **Committing changes** (`git commit`) only records a snapshot in local Git history.
3. **Pushing to GitHub** (`git push`) only uploads source code to `https://github.com/Karunpoojari7/VYUHA-TRACE`. Android phones do not pull Dart source from GitHub.
4. **Flutter hot reload (`r` / `R`)** only works while `flutter run` is actively attached over USB/ADB to a debug session. Once disconnected, the phone runs whatever was last compiled into the installed APK.
5. **GitHub Actions** (`.github/workflows/android-release.yml`) can automatically build a signed release APK and attach it to a GitHub Release when you push a version tag (`v*.*.*`), **but you still must download and install that APK on the phone**.

---

## Your VYUHA TRACE Development & Update Cycle

1. **Develop**: Make changes in `<repo-root>`.
2. **Test**: Run Flutter tests (`flutter analyze`, `flutter test`) and verify backend integration.
3. **Build**: Generate a fresh APK containing the latest code and `API_BASE_URL`.
4. **Install**: Install the new APK on your Android phone (`adb install -r ...`).
5. **Verify**: Test registration, login, and the four services (`Identity`, `Location`, `OSINT`, `AI`).
6. **Publish**: Push source code to GitHub and distribute the signed release APK when ready.

---

## Exact PowerShell Commands (USB Local Testing)

### 1. Pull latest GitHub changes
```powershell
Set-Location "<repo-root>"
git pull origin main
```

### 2. Start the laptop-hosted backend
```powershell
Set-Location "<repo-root>"
.\scripts\start.ps1
docker compose -f infrastructure/docker-compose.yml --env-file .env ps
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health"
```

### 3. Connect phone & configure ADB reverse
Enable **Developer options -> USB debugging** on your Android phone, connect via USB, and authorize the prompt:
```powershell
adb devices -l
adb reverse tcp:8000 tcp:8000
adb reverse --list
```
> **Note**: `adb reverse` must be active whenever the USB-configured APK (`http://127.0.0.1:8000/api/v1`) communicates with your laptop backend.

### 4. Build the updated APK
```powershell
Set-Location "<repo-root>\mobile"
$env:Path = "C:\src\flutter\bin;$env:Path"
$env:JAVA_TOOL_OPTIONS = "-Djava.net.preferIPv4Stack=true"
flutter pub get
flutter build apk --debug --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1
```

### 5. Install and launch on the phone
```powershell
adb install -r "<repo-root>\mobile\build\app\outputs\flutter-apk\app-debug.apk"
adb shell monkey -p com.vyuhatrace.mobile -c android.intent.category.LAUNCHER 1
```

### 6. Inspect live logs if needed
```powershell
adb logcat -s flutter
docker compose -f infrastructure/docker-compose.yml --env-file .env logs -f backend
```

Or run the automated all-in-one script:
```powershell
.\scripts\update-mobile-local.ps1
```
