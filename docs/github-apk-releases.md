# VYUHA TRACE — GitHub APK Releases & Signing Guide

This document explains how signed Android release APKs are built and distributed via GitHub Releases (`https://github.com/Karunpoojari7/VYUHA-TRACE`).

---

## 1. Release Signing Architecture
- `mobile/android/app/build.gradle.kts` loads release signing credentials from either:
  1. `mobile/android/key.properties` (for local release builds, **ignored by Git**), or
  2. Environment variables (`VYUHATRACE_KEYSTORE_PATH`, `VYUHATRACE_KEYSTORE_PASSWORD`, `VYUHATRACE_KEY_ALIAS`, `VYUHATRACE_KEY_PASSWORD`) for CI/CD.
- **No Debug Fallback**: `buildTypes.release` uses `signingConfigs.findByName("release")`. It never falls back to debug keys.

---

## 2. Generating an Upload/Release Keystore (Local, Outside Repo)
Store the keystore outside `<repo-root>` (for example, `C:\Users\<User>\.android\vyuha-release.jks`):
```powershell
keytool -genkey -v `
  -keystore "$env:USERPROFILE\.android\vyuha-release.jks" `
  -keyalg RSA -keysize 2048 -validity 10000 `
  -alias vyuha_release
```
> Keep the keystore file and passwords in a password manager. Never commit `.jks`, `.keystore`, `.p12`, or `key.properties` to Git.

---

## 3. Configuring GitHub Actions Secrets
The workflow [android-release.yml](../.github/workflows/android-release.yml) runs on version tag pushes (`v*.*.*`) or manual `workflow_dispatch`.

Encode your keystore to Base64 in PowerShell (copy directly, do not save inside the repo):
```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("$env:USERPROFILE\.android\vyuha-release.jks")) | Set-Clipboard
```

Add these **Repository Secrets** in GitHub (**Settings -> Secrets and variables -> Actions**):
- `ANDROID_KEYSTORE_BASE64`: Base64-encoded `.jks` keystore
- `ANDROID_KEYSTORE_PASSWORD`: Keystore password
- `ANDROID_KEY_ALIAS`: Key alias (e.g., `vyuha_release`)
- `ANDROID_KEY_PASSWORD`: Key password
- `API_BASE_URL`: Your real `https://` backend endpoint (e.g., Tailscale HTTPS URL)

---

## 4. Publishing a Release (After Approval)
1. Ensure all tests and analysis pass:
   ```powershell
   Set-Location "<repo-root>\mobile"
   $env:Path = "C:\src\flutter\bin;$env:Path"
   flutter analyze
   flutter test
   ```
2. Tag and push an approved version tag:
   ```powershell
   Set-Location "<repo-root>"
   git tag v1.0.0
   git push origin v1.0.0
   ```
3. GitHub Actions will:
   - Run `flutter pub get`, `flutter analyze`, and `flutter test`
   - Validate `API_BASE_URL` uses `https://` and signing secrets are present (without printing secret values)
   - Build `app-release.apk` with `--dart-define=API_BASE_URL=...`
   - Generate `SHA256SUMS.txt`
   - Create a GitHub Release with `vyuha-trace-v1.0.0.apk` and `SHA256SUMS.txt` attached.
