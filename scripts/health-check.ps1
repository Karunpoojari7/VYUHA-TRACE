# VYUHA TRACE — Health Check Script
$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot

Push-Location $RootDir
try {
    docker compose -f infrastructure/docker-compose.yml --env-file .env ps
    try {
        $resp = Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get -TimeoutSec 5
        $resp | ConvertTo-Json -Depth 5
    } catch {
        Write-Warning "Backend health endpoint not reachable at http://localhost:8000/health"
    }
} finally {
    Pop-Location
}
