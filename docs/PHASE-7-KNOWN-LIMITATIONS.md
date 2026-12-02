# PHASE 7 KNOWN LIMITATIONS

1. **Flutter SDK Required for Compilation & Tests**: The Flutter stable SDK is not installed on the current Windows host, so `flutter pub get`, `flutter analyze`, `flutter test`, and Android debug APK builds (`flutter build apk --debug`) have not been executed yet.
2. **Android Gradle Wrapper**: Once Flutter SDK is installed, run `flutter create . --platforms=android,ios` inside `mobile/` (if Gradle wrapper files are needed) followed by `flutter pub get`, `flutter analyze`, `flutter test`, and `flutter build apk --debug`.
3. **iOS Build**: Requires macOS with Xcode for iOS compilation and signing.
