# VYUHA TRACE — Stop Local Docker Compose Stack
$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot

Push-Location $RootDir
try {
    docker compose -f infrastructure/docker-compose.yml --env-file .env down
    Write-Host "VYUHA TRACE containers stopped."
} finally {
    Pop-Location
}
