import 'dart:convert';
import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/material.dart';
import 'package:vyuha_trace_mobile/app/app.dart';
import 'package:vyuha_trace_mobile/core/network/dio_client.dart';
import 'package:vyuha_trace_mobile/core/storage/token_storage.dart';
import 'package:vyuha_trace_mobile/features/authentication/presentation/auth_provider.dart';
import 'package:vyuha_trace_mobile/shared/providers/app_providers.dart';

class _InMemoryTokenStore implements TokenStore {
  String? _access;
  String? _refresh;

  @override
  Future<void> clear() async {
    _access = null;
    _refresh = null;
  }

  @override
  Future<String?> getAccessToken() async => _access;

  @override
  Future<String?> getRefreshToken() async => _refresh;

  @override
  Future<void> saveTokens({
    required String accessToken,
    required String refreshToken,
  }) async {
    _access = accessToken;
    _refresh = refreshToken;
  }
}

class _FakeAdapter implements HttpClientAdapter {
  final Future<ResponseBody> Function(RequestOptions options) handler;

  _FakeAdapter(this.handler);

  @override
  void close({bool force = false}) {}

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<List<int>>? requestStream,
    Future<void>? cancelFuture,
  ) =>
      handler(options);
}

ResponseBody _jsonResponse(Map<String, dynamic> body, int status) {
  return ResponseBody.fromString(
    jsonEncode(body),
    status,
    headers: {
      Headers.contentTypeHeader: [Headers.jsonContentType],
    },
  );
}

void main() {
  testWidgets(
      'Sign In navigates to /home on valid credentials and stores tokens',
      (tester) async {
    final tokenStore = _InMemoryTokenStore();
    final dioClient = DioClient(
      tokenStorage: tokenStore,
      baseUrl: 'http://127.0.0.1:8000/api/v1',
    );
    dioClient.dio.httpClientAdapter = _FakeAdapter((options) async {
      if (options.path == '/auth/login') {
        return _jsonResponse({
          'access_token': 'test-access-jwt',
          'refresh_token': 'test-refresh-token',
          'token_type': 'bearer',
          'expires_in': 900,
          'session_id': 'sess-1',
        }, 200);
      }
      if (options.path == '/auth/me') {
        return _jsonResponse({
          'id': 'user-1',
          'email': 'analyst@vyuha.local',
          'username': 'analyst',
          'role': 'ANALYST',
          'status': 'active',
        }, 200);
      }
      return _jsonResponse({'items': []}, 200);
    });

    await tester.pumpWidget(
      ProviderScope(
        overrides: [dioClientProvider.overrideWithValue(dioClient)],
        child: const VyuhaTraceApp(),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Sign in to your intelligence workspace'), findsOneWidget);

    await tester.enterText(find.byType(TextField).at(0), 'analyst@vyuha.local');
    await tester.enterText(find.byType(TextField).at(1), 'StrongPass123!');
    await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.pumpAndSettle();

    expect(await tokenStore.getAccessToken(), 'test-access-jwt');
    expect(await tokenStore.getRefreshToken(), 'test-refresh-token');
    expect(find.text('Sign in to your intelligence workspace'), findsNothing);
    expect(find.text('Universal Intelligence Search'), findsOneWidget);
  });

  testWidgets(
      'Sign In shows clear error on invalid credentials without losing screen',
      (tester) async {
    final tokenStore = _InMemoryTokenStore();
    final dioClient = DioClient(
      tokenStorage: tokenStore,
      baseUrl: 'http://127.0.0.1:8000/api/v1',
    );
    dioClient.dio.httpClientAdapter = _FakeAdapter((options) async {
      return _jsonResponse({
        'error': {'message': 'Invalid email or password'},
      }, 401);
    });

    await tester.pumpWidget(
      ProviderScope(
        overrides: [dioClientProvider.overrideWithValue(dioClient)],
        child: const VyuhaTraceApp(),
      ),
    );
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).at(0), 'bad@vyuha.local');
    await tester.enterText(find.byType(TextField).at(1), 'wrongpass');
    await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.pumpAndSettle();

    expect(find.text('Invalid email or password'), findsOneWidget);
    expect(find.text('Sign in to your intelligence workspace'), findsOneWidget);
  });

  testWidgets(
      'Sign In shows useful connection message when backend is unreachable',
      (tester) async {
    final tokenStore = _InMemoryTokenStore();
    final dioClient = DioClient(
      tokenStorage: tokenStore,
      baseUrl: 'http://127.0.0.1:8000/api/v1',
    );
    dioClient.dio.httpClientAdapter = _FakeAdapter((options) async {
      throw DioException.connectionError(
        requestOptions: options,
        reason: 'Connection refused',
      );
    });

    await tester.pumpWidget(
      ProviderScope(
        overrides: [dioClientProvider.overrideWithValue(dioClient)],
        child: const VyuhaTraceApp(),
      ),
    );
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).at(0), 'analyst@vyuha.local');
    await tester.enterText(find.byType(TextField).at(1), 'StrongPass123!');
    await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.pumpAndSettle();

    expect(find.textContaining('Unable to reach VYUHA TRACE backend'),
        findsOneWidget);
    expect(find.text('Sign in to your intelligence workspace'), findsOneWidget);
  });

  testWidgets(
      'Persisted session redirects to /home and logout returns to /login',
      (tester) async {
    final tokenStore = _InMemoryTokenStore();
    await tokenStore.saveTokens(
      accessToken: 'stored-access',
      refreshToken: 'stored-refresh',
    );
    final dioClient = DioClient(
      tokenStorage: tokenStore,
      baseUrl: 'http://127.0.0.1:8000/api/v1',
    );
    dioClient.dio.httpClientAdapter = _FakeAdapter((options) async {
      if (options.path == '/auth/me') {
        return _jsonResponse({
          'id': 'user-1',
          'email': 'analyst@vyuha.local',
          'username': 'analyst',
          'role': 'ANALYST',
          'status': 'active',
        }, 200);
      }
      return _jsonResponse({'items': []}, 200);
    });

    late WidgetRef capturedRef;
    await tester.pumpWidget(
      ProviderScope(
        overrides: [dioClientProvider.overrideWithValue(dioClient)],
        child: Consumer(
          builder: (context, ref, _) {
            capturedRef = ref;
            return const VyuhaTraceApp();
          },
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Universal Intelligence Search'), findsOneWidget);

    capturedRef.read(authProvider.notifier).logout();
    await tester.pumpAndSettle();

    expect(await tokenStore.getAccessToken(), isNull);
    expect(find.text('Sign in to your intelligence workspace'), findsOneWidget);
  });

  testWidgets(
      'Create Account validates input, handles duplicate email, and succeeds',
      (tester) async {
    final tokenStore = _InMemoryTokenStore();
    final dioClient = DioClient(
      tokenStorage: tokenStore,
      baseUrl: 'http://127.0.0.1:8000/api/v1',
    );
    var returnConflict = true;
    dioClient.dio.httpClientAdapter = _FakeAdapter((options) async {
      if (options.path == '/auth/register') {
        if (returnConflict) {
          return _jsonResponse({
            'error': {'message': 'Email is already registered'},
          }, 409);
        }
        return _jsonResponse({
          'id': 'user-new',
          'email': 'newuser@example.com',
          'username': 'new_user',
          'role': 'PUBLIC_USER',
          'status': 'active',
        }, 201);
      }
      return _jsonResponse({'items': []}, 200);
    });

    await tester.pumpWidget(
      ProviderScope(
        overrides: [dioClientProvider.overrideWithValue(dioClient)],
        child: const VyuhaTraceApp(),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('Create an account'));
    await tester.pumpAndSettle();
    expect(find.text('Create Account'), findsOneWidget);

    // Weak password check
    await tester.enterText(find.byType(TextField).at(0), 'newuser@example.com');
    await tester.enterText(find.byType(TextField).at(1), 'new_user');
    await tester.enterText(find.byType(TextField).at(2), 'short');
    await tester.tap(find.widgetWithText(FilledButton, 'Create account'));
    await tester.pumpAndSettle();
    expect(
        find.text('Password must be at least 12 characters.'), findsOneWidget);

    // Duplicate email 409 error from backend
    await tester.enterText(find.byType(TextField).at(2), 'StrongPass123!');
    await tester
        .ensureVisible(find.widgetWithText(FilledButton, 'Create account'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Create account'));
    await tester.pumpAndSettle();
    expect(find.text('Email is already registered'), findsOneWidget);

    // Successful registration navigates back to /login with confirmation
    returnConflict = false;
    await tester
        .ensureVisible(find.widgetWithText(FilledButton, 'Create account'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Create account'));
    await tester.pumpAndSettle();
    expect(find.text('Sign in to your intelligence workspace'), findsOneWidget);
    expect(find.text('Account created successfully. Please sign in.'),
        findsOneWidget);
  });
}
