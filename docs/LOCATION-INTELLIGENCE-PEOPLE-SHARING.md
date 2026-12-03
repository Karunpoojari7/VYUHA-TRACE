# VYUHA TRACE — Consent-Based People Location Intelligence

## 1. Architecture Overview
VYUHA TRACE Location Intelligence combines personal GPS telemetry (`Device`, `Consent`, `LocationSession`, `LocationEvent` in PostgreSQL/PostGIS) with a consent-first people location-sharing layer (`LocationInvitation`, `LocationConnection`, `LocationSharingPreference`).

- **No stealth tracking**: Location is never looked up by phone number, email, IMEI, or IP address.
- **Zero-trust defaults**: Accepting an invitation creates a connection with `share_to_requester=False`, `share_to_recipient=False`, and `history_to_*=False`. Sharing remains disabled until explicitly enabled by each user.

---

## 2. Invitation Workflow & Consent Model
1. **Invite**: User A calls `POST /api/v1/location/invitations` with an optional relationship label (`Father`, `Mother`, `Friend`, `Family`, `Trusted Contact`) and expiry (default 48h). Backend stores only `SHA-256(token)` (`token_hash`) and returns the raw `invitation_token` once.
2. **Preview**: User B calls `POST /api/v1/location/invitations/preview` to see the inviter's username, relationship label, and expiry before deciding.
3. **Accept / Reject**: User B explicitly calls `/accept` (single-use atomic) or `/reject`. Inviters can revoke unused invitations via `DELETE /api/v1/location/invitations/{id}`.
4. **Per-Connection Permissions**: Either user toggles `share_my_location` and `share_my_history` per connection via `PATCH /api/v1/location/connections/{id}/permissions`, or removes the connection via `DELETE /api/v1/location/connections/{id}`.
5. **Master Sharing Controls**: Users control `start` (15m, 1h, 8h, or manual), `pause`, `resume`, `stop`, `precision_mode` (`precise` vs `approximate`), `allow_history_sharing`, and `allow_background_sharing` via `POST /api/v1/location/sharing/control`.

---

## 3. Database Design & Migration
- **Alembic Migration**: `backend/migrations/versions/a1b2c3d4e5f6_add_people_location_sharing.py` (`dc86392a786b -> a1b2c3d4e5f6`), applied to `vyuha-postgres` without deleting any existing data.
- **Tables Added**:
  - `location_invitations`: `id`, `inviter_user_id`, `relationship_label`, `token_hash` (unique), `expires_at`, `accepted_at`, `accepted_by_user_id`, `rejected_at`, `revoked_at`, `created_at`
  - `location_connections`: `id`, `requester_user_id`, `recipient_user_id`, `requester_label`, `recipient_label`, `connection_status`, `share_to_requester`, `share_to_recipient`, `history_to_requester`, `history_to_recipient`, `created_at`, `accepted_at`, `revoked_at`
  - `location_sharing_preferences`: `user_id` (PK), `sharing_status`, `precision_mode`, `allow_history_sharing`, `allow_background_sharing`, `started_at`, `expires_at`, `paused_at`, `stopped_at`, `updated_at`
- **Spatial Storage**: `location_events` continues using PostGIS `GEOGRAPHY(POINT, 4326)` with 30-day `retention_expires_at`.

---

## 4. API Endpoints (`/api/v1/location/...`)
- `POST /invitations`, `GET /invitations`, `POST /invitations/preview`, `POST /invitations/accept`, `POST /invitations/reject`, `DELETE /invitations/{id}`
- `GET /connections`, `PATCH /connections/{id}/permissions`, `DELETE /connections/{id}`
- `GET /sharing/status`, `POST /sharing/control`
- `GET /people/shared` — Returns authorized contacts' locations with server-computed freshness (`live` <= 2m, `last_known` <= 15m, `stale` > 15m, `paused`, `stopped`) and optional approximate rounding (`round(..., 2)`). Never returns coordinates when `stopped` or expired.
- `GET /people/{connection_id}/history` — Returns authorized history (`date` filter supported) only when both connection `history_to_*` and owner `allow_history_sharing` are enabled (`403` otherwise).

---

## 5. Flutter Mobile Experience & Android Permissions
- **5-Tab Location Intelligence** (`mobile/lib/features/location/presentation/location_screen.dart`):
  1. **Live Map**: Interactive `FlutterMap` with `My Location` + contact initials markers colored by freshness, `Fit All`, `My Location`, `Refresh`, `All`/`Live Only` filter, legend, tapped contact detail card, and personal GPS Start/Pause/Resume/Stop controls.
  2. **My People**: Accepted connections with per-contact location/history toggles and connection removal.
  3. **Invitations**: Generate/copy invitation codes, preview/accept/reject incoming codes, and revoke sent invitations.
  4. **History**: View personal or authorized contact trails with 30-day retention notice.
  5. **Sharing**: Duration (`15 min`, `1 hour`, `8 hours`, `Until stopped`), `Approximate Precision Mode`, `Allow History Sharing`, `Allow Background Sharing`, and viewer revocation list.
- **Android Permissions**: Preserves `ACCESS_COARSE_LOCATION`, `ACCESS_FINE_LOCATION`, `ACCESS_BACKGROUND_LOCATION`, `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_LOCATION`, and `POST_NOTIFICATIONS` with explicit in-app consent dialog before GPS collection and persistent foreground notification while streaming.

---

## 6. Verification & Known Limitations
- **Backend pytest** (`pytest tests/ -q`): **72 passed in 11.57s** (including `test_people_location_sharing_e2e_and_isolation`).
- **Flutter**: `dart format lib test` passed; `flutter analyze` **0 errors, 0 warnings**; `flutter test` **14/14 passed** (including `people_location_test.dart`).
- **APK**: `D:\VYUHA TRACE\mobile\build\app\outputs\flutter-apk\app-debug.apk` (**`174.95 MB`**) built with `API_BASE_URL=http://127.0.0.1:8000/api/v1`, installed on `10BE6D23SY000JR` (`V2338`) with `adb reverse tcp:8000 tcp:8000`, and launched.
- **Known Limitations**:
  - Uses 20-second polling (`Timer.periodic`) for live map refreshes rather than WebSockets; designed so WebSocket push can be added cleanly later.
  - Multi-user phone-to-phone testing requires a second authenticated device or second user account accepting an invitation.
