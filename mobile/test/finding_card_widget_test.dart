import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:vyuha_trace_mobile/core/widgets/finding_card.dart';
import 'package:vyuha_trace_mobile/shared/models/api_models.dart';

void main() {
  testWidgets('FindingCard never presents ai_interpretation as verified',
      (tester) async {
    const finding = IntelligenceFindingModel(
      findingId: 'ai-1',
      findingType: 'ai_interpretation',
      sourceName: 'ollama',
      sourceReference: 'ai:summary',
      observedAt: null,
      collectedAt: '2026-12-02T10:00:00Z',
      verificationStatus: 'verified',
      confidenceLevel: 'LOW',
      data: {'summary': 'Hypothesis'},
      limitations: ['Secondary interpretation only.'],
    );

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: FindingCard(finding: finding),
        ),
      ),
    );

    expect(find.text('ollama'), findsOneWidget);
    expect(find.textContaining('unverified'), findsOneWidget);
  });
}
