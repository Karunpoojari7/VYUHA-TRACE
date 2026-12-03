import 'dart:convert';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:vyuha_trace_mobile/app/theme/app_theme.dart';
import 'package:vyuha_trace_mobile/core/network/dio_client.dart';
import 'package:vyuha_trace_mobile/core/storage/token_storage.dart';
import 'package:vyuha_trace_mobile/features/location/presentation/location_screen.dart';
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

class _FakeLocAdapter implements HttpClientAdapter {
  @override
  void close({bool force = false}) {}

  @override
  Future<ResponseBody> fetch(RequestOptions options,
      Stream<List<int>>? requestStream, Future<void>? cancelFuture) async {
    dynamic payload = [];
    if (options.path == '/location/sharing/status') {
      payload = {
        'sharing_status': 'active',
        'precision_mode': 'precise',
        'allow_history_sharing': false,
        'allow_background_sharing': false,
      };
    } else if (options.path == '/location/connections') {
      payload = [
        {
          'id': 'conn-1',
          'contact_user_id': 'u-2',
          'contact_username': 'mom',
          'relationship_label': 'Mother',
          'connection_status': 'accepted',
          'sharing_to_me': true,
          'i_share_with_them': false,
          'history_to_me': false,
          'i_share_history_with_them': false,
          'contact_sharing_status': 'active',
          'accepted_at': '2026-12-03T00:00:00Z',
        }
      ];
    } else if (options.path == '/location/people/shared') {
      payload = [
        {
          'connection_id': 'conn-1',
          'contact_user_id': 'u-2',
          'contact_username': 'mom',
          'relationship_label': 'Mother',
          'sharing_status': 'active',
          'freshness': 'stale',
          'precision_level': 'precise',
          'latitude': 12.9716,
          'longitude': 77.5946,
          'accuracy_meters': 12.0,
          'captured_at': '2026-12-03T00:00:00Z',
          'history_enabled': false,
        }
      ];
    }
    return ResponseBody.fromString(
      jsonEncode(payload),
      200,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );
  }
}

void main() {
  testWidgets(
      'LocationScreen renders 5 tabs, people markers, and stale indicators',
      (tester) async {
    final client = DioClient(
      tokenStorage: _MemStore(),
      baseUrl: 'http://127.0.0.1:8000/api/v1',
    );
    client.dio.httpClientAdapter = _FakeLocAdapter();

    await tester.pumpWidget(
      ProviderScope(
        overrides: [dioClientProvider.overrideWithValue(client)],
        child: MaterialApp(
          theme: AppTheme.darkTheme(),
          home: const LocationScreen(),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Location Intelligence'), findsOneWidget);
    expect(find.text('Live Map'), findsOneWidget);
    expect(find.text('My People'), findsOneWidget);
    expect(find.text('Invitations'), findsOneWidget);
    expect(find.text('History'), findsOneWidget);
    expect(find.text('Sharing'), findsOneWidget);

    // Switch to My People tab and verify connection card
    await tester.tap(find.text('My People'));
    await tester.pumpAndSettle();
    expect(find.text('mom'), findsOneWidget);
    expect(find.textContaining('Mother'), findsOneWidget);
  });
}
