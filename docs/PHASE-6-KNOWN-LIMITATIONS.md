# PHASE 6 KNOWN LIMITATIONS

1. **Live Ollama Inference**: Automated tests mock Ollama HTTP responses (`respx`) and test the deterministic offline fallback; live LLM synthesis quality depends on having Ollama running locally with a downloaded model (e.g. `ollama pull llama3.2:3b` or `llama3.1:8b`).
2. **Context Window Cap**: Prompts are truncated to `12,000` characters (`num_ctx=4096`) to stay within 6GB VRAM / 16GB RAM limits; very large investigations should use deterministic correlation and filtering before LLM synthesis.
