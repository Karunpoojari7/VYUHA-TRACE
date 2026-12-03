import 'package:flutter_test/flutter_test.dart';
import 'package:vyuha_trace_mobile/core/storage/token_storage.dart';

class InMemoryTokenStore implements TokenStore {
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
  Future<void> saveTokens(
      {required String accessToken, required String refreshToken}) async {
    _access = accessToken;
    _refresh = refreshToken;
  }
}

void main() {
  test('TokenStore saves, reads, and clears tokens', () async {
    final store = InMemoryTokenStore();
    await store.saveTokens(accessToken: 'acc-1', refreshToken: 'ref-1');
    expect(await store.getAccessToken(), 'acc-1');
    expect(await store.getRefreshToken(), 'ref-1');
    await store.clear();
    expect(await store.getAccessToken(), isNull);
    expect(await store.getRefreshToken(), isNull);
  });
}
