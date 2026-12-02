import 'package:flutter_test/flutter_test.dart';
import 'package:vyuha_trace_mobile/shared/models/api_models.dart';

void main() {
  test('IntelligenceFindingModel parses JSON accurately', () {
    final model = IntelligenceFindingModel.fromJson({
      'finding_id': 'f-1',
      'finding_type': 'directly_observed_fact',
      'source_name': 'phonenumbers',
      'source_reference': 'libphonenumber_metadata',
      'observed_at': null,
      'collected_at': '2026-12-02T10:00:00Z',
      'verification_status': 'verified',
      'confidence_level': 'HIGH',
      'data': {'is_valid': true},
      'limitations': ['No GPS lookup.'],
    });
    expect(model.findingId, 'f-1');
    expect(model.confidenceLevel, 'HIGH');
    expect(model.limitations.first, 'No GPS lookup.');
  });

  test('LocationEventModel parses coordinates and accuracy', () {
    final ev = LocationEventModel.fromJson({
      'id': 'loc-1',
      'source_type': 'authorized_gps',
      'precision_level': 'precise',
      'latitude': 12.9716,
      'longitude': 77.5946,
      'accuracy_meters': 8.5,
      'uncertainty_radius_km': null,
      'verification_status': 'verified',
      'captured_at': '2026-12-02T10:00:00Z',
    });
    expect(ev.latitude, 12.9716);
    expect(ev.accuracyMeters, 8.5);
  });
}
