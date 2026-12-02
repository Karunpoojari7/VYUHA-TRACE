# VYUHA TRACE — Security Architecture

- **Password Hashing**: Argon2id (`time_cost=3, memory_cost=65536, parallelism=4`).
- **Tokens & Sessions**: 15-minute JWT access tokens (`HS256`) + 7-day opaque refresh tokens stored as SHA-256 hashes. Refresh token reuse revokes the entire token family.
- **Cryptography**: Separate `ENCRYPTION_KEY` (Fernet encryption-at-rest) and `HMAC_KEY` (HMAC-SHA256 deduplication fingerprints).
- **SSRF & DNS Rebinding Defense** (`app/utils/ssrf_client.py`):
  - Blocks private, loopback, link-local (cloud metadata `169.254.169.254`), CGNAT, multicast, reserved, and IPv4-mapped IPv6 addresses.
  - Resolves DNS once per hop and pins the validated IP with explicit `Host` and TLS SNI (`sni_hostname`).
  - Disables automatic redirects and re-validates every redirect hop independently.
- **AI Security**: Untrusted OSINT data is sanitized and wrapped in `<UNTRUSTED_OSINT_DATA>` delimiters; confidence is capped at underlying evidence reliability; unsupported claims are rejected.
- **Privacy & Compliance**: Designed around data minimization, purpose-specific consent, revocability, retention expiration, and append-only audit logging aligned with India's Digital Personal Data Protection (DPDP) principles.
