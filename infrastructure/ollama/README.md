# Ollama Local AI Inference

VYUHA TRACE connects to Ollama optionally via `OLLAMA_BASE_URL` (default `http://host.docker.internal:11434`).
If Ollama is unavailable, all Identity, Location, OSINT, and Unified Investigation endpoints continue to operate normally, and AI endpoints return structured degraded/unavailable status without crashing.

Recommended local model:
```powershell
ollama pull llama3.1:8b
```
