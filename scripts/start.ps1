# VYUHA TRACE — Start Local Docker Compose Stack
$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot

Push-Location $RootDir
try {
    docker compose -f infrastructure/docker-compose.yml --env-file .env up -d --build
    Write-Host "VYUHA TRACE containers started. Swagger UI: http://localhost:8000/docs"
} finally {
    Pop-Location
}
