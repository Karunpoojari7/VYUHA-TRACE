# SECURITY AND PRIVACY REVIEW

## 1. Existing Backend Security Controls (Verified)
- **Authentication**: Argon2id password hashing; 15-minute JWT access tokens; opaque refresh tokens hashed with SHA-256 and rotated on use with token-family reuse revocation.
- **Cryptography**: Separate `ENCRYPTION_KEY` (Fernet) and `HMAC_KEY` (HMAC-SHA256) for sensitive identifiers.
- **SSRF & DNS Rebinding**: `safe_http_get` pins resolved public IPs, preserves TLS SNI, disables automatic redirects, re-validates every redirect hop, and blocks private/loopback/link-local/metadata/IPv4-mapped-IPv6 ranges.
- **Audit Logging**: Append-only `audit_logs` table and structured JSON log redaction filter.
- **AI Hardening**: `<UNTRUSTED_OSINT_DATA>` delimiters, prompt-injection marker filtering, confidence capping, and unsupported-claim rejection.

## 2. Web Frontend Security Requirements (Phases 1–3, 5–6)
- **Token Storage**: Store short-lived `access_token` in memory (`AuthContext`); store `refresh_token` only in memory/sessionStorage (never log tokens, never place tokens in URLs).
- **XSS Prevention**: Never use `dangerouslySetInnerHTML` on OSINT findings, WHOIS/RDAP text, DNS TXT records, or AI summaries. Render all untrusted strings as escaped React text nodes.
- **URL Safety**: Validate any external `source_reference` / `source_url` before rendering clickable links (`https://` or `http://` only; block `javascript:` and `data:` URIs) with `rel="noopener noreferrer"`.
- **Privacy UX**: Display explicit consent notices before GPS sharing; never imply phone numbers or IMEIs can yield GPS coordinates.

## 3. Android Security Requirements (Phase 4)
- **Secure Token Storage**: Use AndroidX `EncryptedSharedPreferences` backed by Android Keystore (`MasterKey.KeyScheme.AES256_GCM`).
- **Transport Security**: Enforce HTTPS (`usesCleartextTraffic="false"` in release; explicit debug-only localhost exception for emulator `10.0.2.2`).
- **Location & Consent**: Request `ACCESS_FINE_LOCATION` / `ACCESS_COARSE_LOCATION` explicitly; require active backend consent + session before starting foreground location service; display persistent notification during active sharing; stop immediately on consent revocation or logout.
- **Logging**: Disable verbose HTTP body logging in release builds so tokens and coordinates never appear in Logcat.
