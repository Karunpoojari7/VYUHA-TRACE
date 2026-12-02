# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in VYUHA TRACE, please report it privately to the maintainers rather than opening a public issue.

## Security Architecture Highlights

- **Password Hashing**: Argon2id (`argon2-cffi`).
- **Tokens**: Short-lived JWT access tokens + rotating, revocable refresh tokens.
- **Data Protection**: Separate encryption-at-rest key and HMAC-SHA256 fingerprinting key for sensitive identifiers.
- **SSRF & DNS Rebinding Defense**: Custom outbound HTTP client with IP pinning, private/loopback/link-local/metadata IP blocking, redirect re-validation, and TLS SNI verification.
- **Audit Logging**: Append-only audit trail for authentication, authorization failures, consent changes, location access, OSINT jobs, and AI reports.
- **AI Prompt Injection Defense**: Strict separation of system instructions and untrusted OSINT inputs, Pydantic schema validation, and evidence-grounded confidence rules.
