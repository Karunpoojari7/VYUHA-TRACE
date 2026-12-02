# Flutter Installation & Build Guide — VYUHA TRACE Mobile

## Prerequisites
- **Flutter SDK (stable)** (`>=3.4.0 <4.0.0` Dart SDK) added to `PATH`
- **Java JDK 17/21** (`JAVA_HOME` configured)
- **Android SDK** (`ANDROID_HOME` configured)

## Commands
```powershell
cd mobile
flutter pub get
flutter analyze
flutter test
flutter build apk --debug --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
```
For production HTTPS builds:
```powershell
flutter build apk --release --dart-define=API_BASE_URL=https://api.your-domain.tld/api/v1
```
