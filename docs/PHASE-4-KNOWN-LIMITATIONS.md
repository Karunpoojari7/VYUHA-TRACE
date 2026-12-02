# PHASE 4 KNOWN LIMITATIONS

1. **In-Flight External Call Cancellation**: If an external HTTP/DNS provider call is already mid-flight inside a Celery worker when `/cancel` is called, the current step may complete before the worker checks `inv.cancelled` and halts subsequent steps; `/cancel` reports this honestly via `cancellation_note`.
2. **Optional External Providers**: Ollama and MaxMind GeoLite2 remain optional; when absent, deterministic fallback analysis and network/RDAP metadata are returned.
3. **Browser UI Click-Through**: Automated Chrome click-through remains pending because Chrome remote debugging was not enabled on the host; UI components and live API/Celery flows were verified via Vitest and live Docker HTTP tests.
