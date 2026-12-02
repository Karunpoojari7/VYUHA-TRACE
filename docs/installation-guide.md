# VYUHA TRACE — Installation Guide (Windows 11 + Docker Desktop)

## Prerequisites
- Windows 11 with **Docker Desktop** running.
- PowerShell 5.1+ or PowerShell 7+.
- Optional: **Ollama** installed on Windows host (`ollama pull llama3.1:8b`).

## Quick Setup
1. Run `.\scripts\setup.ps1` to generate `.env` from `.env.example` with cryptographic keys (if `.env` does not exist).
2. Run `.\scripts\start.ps1` to build and start PostgreSQL/PostGIS, Redis, FastAPI backend, and Celery worker.
3. Run database migrations:
   ```powershell
   docker compose -f infrastructure/docker-compose.yml exec backend alembic upgrade head
   ```
4. Verify health:
   `.\scripts\health-check.ps1` or open `http://localhost:8000/docs`.
