import 'dart:convert';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:vyuha_trace_mobile/app/theme/app_theme.dart';
import 'package:vyuha_trace_mobile/core/network/dio_client.dart';
import 'package:vyuha_trace_mobile/core/storage/token_storage.dart';
import 'package:vyuha_trace_mobile/core/widgets/osint_report_view.dart';
import 'package:vyuha_trace_mobile/features/ai/presentation/ai_screen.dart';
import 'package:vyuha_trace_mobile/features/authentication/presentation/auth_provider.dart';
import 'package:vyuha_trace_mobile/features/home/presentation/home_screen.dart';
import 'package:vyuha_trace_mobile/features/investigations/presentation/investigation_history_screen.dart';
import 'package:vyuha_trace_mobile/features/settings/presentation/settings_screen.dart';
import 'package:vyuha_trace_mobile/shared/models/api_models.dart';
import 'package:vyuha_trace_mobile/shared/providers/app_providers.dart';

class _MemStore implements TokenStore {
  @override
  Future<void> clear() async {}
  @override
  Future<String?> getAccessToken() async => 'tok';
  @override
  Future<String?> getRefreshToken() async => 'ref';
  @override
  Future<void> saveTokens(
      {required String accessToken, required String refreshToken}) async {}
}

class _CallbackAdapter implements HttpClientAdapter {
  final Future<ResponseBody> Function(RequestOptions options) onFetch;
  _CallbackAdapter(this.onFetch);

  @override
  void close({bool force = false}) {}

  @override
  Future<ResponseBody> fetch(RequestOptions options,
          Stream<List<int>>? requestStream, Future<void>? cancelFuture) =>
      onFetch(options);
}

class _AuthedNotifier extends AuthNotifier {
  _AuthedNotifier(super.repo) {
    state = const AuthState(
      user: UserModel(
        id: 'u-1',
        email: 'analyst@example.com',
        username: 'analyst',
        role: 'ANALYST',
        status: 'active',
        createdAt: '2026-12-01T00:00:00Z',
      ),
      isLoading: false,
      isInitialized: true,
    );
  }
}

ResponseBody _json(dynamic body, int status) => ResponseBody.fromString(
      jsonEncode(body),
      status,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );

Widget _wrap(String keyName, Widget child, DioClient client) => ProviderScope(
      key: ValueKey(keyName),
      overrides: [
        dioClientProvider.overrideWithValue(client),
        authProvider.overrideWith(
          (ref) => _AuthedNotifier(ref.watch(authRepositoryProvider)),
        ),
      ],
      child: MaterialApp(theme: AppTheme.darkTheme(), home: child),
    );

void main() {
  testWidgets('OsintReportView renders sections and keeps raw JSON collapsed',
      (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: AppTheme.darkTheme(),
        home: Scaffold(
          body: ListView(
            children: const [
              OsintReportView(
                title: 'DOMAIN OSINT Report',
                investigationId: 'job-123',
                targetType: 'domain',
                targetDisplay: 'example.com',
                status: 'completed',
                findings: [
                  IntelligenceFindingModel(
                    findingId: 'f-1',
                    findingType: 'dns_record',
                    sourceName: 'DNS Resolver',
                    sourceReference: 'example.com',
                    observedAt: '2026-12-03T00:00:00Z',
                    collectedAt: '2026-12-03T00:00:01Z',
                    verificationStatus: 'verified',
                    confidenceLevel: 'HIGH',
                    data: {
                      'a_records': ['93.184.216.34']
                    },
                    limitations: ['Public DNS only.'],
                  ),
                ],
                rawResponse: {'secret_raw_key': 'raw_value_hidden_initially'},
              ),
            ],
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('DOMAIN INTELLIGENCE'), findsOneWidget);
    expect(find.text('Key Findings (1)'), findsOneWidget);
    expect(find.text('Identified Information'), findsOneWidget);
    expect(find.text('Evidence & Sources'), findsOneWidget);
    expect(find.text('Investigation Limitations'), findsOneWidget);
    expect(find.textContaining('raw_value_hidden_initially'), findsNothing);
    expect(find.textContaining('job-123'), findsNothing);
  });

  testWidgets('HomeScreen sends value field and handles HTTP 422 gracefully',
      (tester) async {
    Map<String, dynamic>? capturedBody;
    final client = DioClient(
      tokenStorage: _MemStore(),
      baseUrl: 'http://127.0.0.1:8000/api/v1',
    );
    client.dio.httpClientAdapter = _CallbackAdapter((options) async {
      if (options.path == '/investigate' && options.method == 'POST') {
        capturedBody = options.data as Map<String, dynamic>;
        return _json({'detail': 'Invalid phone format'}, 422);
      }
      return _json([], 200);
    });

    await tester.pumpWidget(_wrap('home_422', const HomeScreen(), client));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).first, 'example.com');
    await tester.tap(find.text('Investigate'));
    await tester.pumpAndSettle();

    expect(capturedBody?['value'], 'example.com');
    expect(capturedBody?['execute_sync'], true);
    expect(find.textContaining('Investigation could not be started'),
        findsOneWidget);
  });

  testWidgets('History, AI Online, and Profile screens render cleanly',
      (tester) async {
    final client = DioClient(
      tokenStorage: _MemStore(),
      baseUrl: 'http://127.0.0.1:8000/api/v1',
    );
    client.dio.httpClientAdapter = _CallbackAdapter((options) async {
      if (options.path == '/investigate') {
        return _json([
          {
            'investigation_id': 'osint-job-1',
            'input_type': 'domain',
            'status': 'completed',
            'created_at': '2026-12-03T00:00:00Z',
            'service_used': 'osint',
            'finding_count': 2,
            'target_preview': 'example.com',
          }
        ], 200);
      }
      if (options.path == '/ai/status') {
        return _json({
          'available': true,
          'model_available': true,
          'configured_model': 'qwen3:4b',
          'available_models': ['qwen3:4b'],
        }, 200);
      }
      if (options.path == '/auth/me') {
        return _json({
          'id': 'u-1',
          'email': 'analyst@example.com',
          'username': 'analyst',
          'role': 'ANALYST',
          'status': 'active',
        }, 200);
      }
      if (options.path == '/auth/sessions') {
        return _json([
          {
            'id': 'sess-12345678',
            'ip_address': '127.0.0.1',
            'expires_at': '2026-12-10T00:00:00Z',
            'revoked_at': null,
          }
        ], 200);
      }
      return _json({}, 200);
    });

    await tester
        .pumpWidget(_wrap('hist', const InvestigationHistoryScreen(), client));
    await tester.pumpAndSettle();
    expect(find.text('DOMAIN • example.com'), findsOneWidget);

    await tester.pumpWidget(_wrap('ai', const AiScreen(), client));
    await tester.pumpAndSettle();
    expect(find.text('Ollama Online (qwen3:4b)'), findsOneWidget);

    await tester.pumpWidget(_wrap('prof', const SettingsScreen(), client));
    await tester.pumpAndSettle();
    expect(find.text('Profile & Account'), findsOneWidget);
    expect(find.text('analyst@example.com'), findsWidgets);
  });
}
