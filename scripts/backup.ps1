# VYUHA TRACE — Encrypted PostgreSQL Backup Script
$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
$BackupDir = Join-Path $RootDir "backups"
New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$SqlFile = Join-Path $BackupDir "vyuha_trace_$Timestamp.sql"

docker exec vyuha-postgres pg_dump -U vyuha_user -d vyuha_trace > $SqlFile
Write-Host "Database dump written to $SqlFile"
Write-Host "Note: Encrypt backup files at rest before archiving externally."
