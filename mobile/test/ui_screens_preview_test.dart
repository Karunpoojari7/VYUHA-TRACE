import 'dart:convert';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:vyuha_trace_mobile/app/theme/app_theme.dart';
import 'package:vyuha_trace_mobile/core/network/dio_client.dart';
import 'package:vyuha_trace_mobile/core/storage/token_storage.dart';
import 'package:vyuha_trace_mobile/features/ai/presentation/ai_screen.dart';
import 'package:vyuha_trace_mobile/features/authentication/presentation/auth_provider.dart';
import 'package:vyuha_trace_mobile/features/authentication/presentation/login_screen.dart';
import 'package:vyuha_trace_mobile/features/authentication/presentation/register_screen.dart';
import 'package:vyuha_trace_mobile/features/home/presentation/home_screen.dart';
import 'package:vyuha_trace_mobile/features/identity/presentation/identity_screen.dart';
import 'package:vyuha_trace_mobile/features/location/presentation/location_screen.dart';
import 'package:vyuha_trace_mobile/features/osint/presentation/osint_screen.dart';
import 'package:vyuha_trace_mobile/features/settings/presentation/settings_screen.dart';
import 'package:vyuha_trace_mobile/features/splash/presentation/splash_screen.dart';
import 'package:vyuha_trace_mobile/shared/models/api_models.dart';
import 'package:vyuha_trace_mobile/shared/providers/app_providers.dart';

class _MemStore implements TokenStore {
  @override
  Future<void> clear() async {}
  @override
  Future<String?> getAccessToken() async => null;
  @override
  Future<String?> getRefreshToken() async => null;
  @override
  Future<void> saveTokens(
      {required String accessToken, required String refreshToken}) async {}
}

class _StubAdapter implements HttpClientAdapter {
  @override
  void close({bool force = false}) {}
  @override
  Future<ResponseBody> fetch(RequestOptions options,
      Stream<List<int>>? requestStream, Future<void>? cancelFuture) async {
    if (options.path == '/ai/status') {
      return ResponseBody.fromString(
        jsonEncode({'available': false, 'configured_model': 'llama3.1:8b'}),
        200,
        headers: {
          Headers.contentTypeHeader: [Headers.jsonContentType]
        },
      );
    }
    return ResponseBody.fromString(
      jsonEncode([]),
      200,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType]
      },
    );
  }
}

class _AuthenticatedNotifier extends AuthNotifier {
  _AuthenticatedNotifier(super.repo) {
    state = const AuthState(
      user: UserModel(
        id: 'u-1',
        email: 'analyst@vyuha.local',
        username: 'analyst',
        role: 'ANALYST',
        status: 'active',
      ),
      isLoading: false,
      isInitialized: true,
    );
  }
}

Widget _wrap(String keyName, Widget child, DioClient client,
    {bool authenticated = false}) {
  return ProviderScope(
    key: ValueKey(keyName),
    overrides: [
      dioClientProvider.overrideWithValue(client),
      if (authenticated)
        authProvider.overrideWith(
          (ref) => _AuthenticatedNotifier(ref.watch(authRepositoryProvider)),
        ),
    ],
    child: MaterialApp(
      theme: AppTheme.darkTheme(),
      debugShowCheckedModeBanner: false,
      home: child,
    ),
  );
}

void main() {
  testWidgets(
      'Render all branded screens without overflow and capture previews',
      (tester) async {
    final client = DioClient(
      tokenStorage: _MemStore(),
      baseUrl: 'http://127.0.0.1:8000/api/v1',
    );
    client.dio.httpClientAdapter = _StubAdapter();

    tester.view.physicalSize = const Size(1170, 2532);
    tester.view.devicePixelRatio = 3.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final screens = <(String, Widget, bool)>[
      ('02_splash_screen.png', const SplashScreen(), false),
      ('03_login_screen.png', const LoginScreen(), false),
      ('04_register_screen.png', const RegisterScreen(), false),
      ('05_home_dashboard.png', const HomeScreen(), true),
      ('06_identity_screen.png', const IdentityScreen(), true),
      ('07_location_screen.png', const LocationScreen(), true),
      ('08_osint_screen.png', const OsintScreen(), true),
      ('09_ai_screen.png', const AiScreen(), true),
      ('10_settings_screen.png', const SettingsScreen(), true),
    ];

    for (final (filename, widget, authed) in screens) {
      await tester
          .pumpWidget(_wrap(filename, widget, client, authenticated: authed));
      if (widget is SplashScreen) {
        await tester.pump(const Duration(milliseconds: 350));
      } else {
        await tester.pumpAndSettle();
      }
      await expectLater(
        find.byType(MaterialApp),
        matchesGoldenFile('../../docs/screenshots/mobile/$filename'),
      );
    }

    // Verify compact screen (320px) + 1.3x text scaling on HomeScreen without overflow
    tester.view.physicalSize = const Size(640, 1136);
    tester.view.devicePixelRatio = 2.0;
    tester.platformDispatcher.textScaleFactorTestValue = 1.3;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

    await tester.pumpWidget(
        _wrap('compact_home', const HomeScreen(), client, authenticated: true));
    await tester.pumpAndSettle();
    expect(find.text('Your intelligence. Your investigation.'), findsOneWidget);
  });
}
