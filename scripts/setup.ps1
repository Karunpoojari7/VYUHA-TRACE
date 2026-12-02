# VYUHA TRACE — Initial Setup Script (Windows 11)
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $RootDir ".env"
$EnvExample = Join-Path $RootDir ".env.example"

function New-HexSecret([int]$Bytes = 32) {
    $buf = New-Object byte[] $Bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($buf)
    return ($buf | ForEach-Object { $_.ToString("x2") }) -join ""
}

function New-Base64Secret([int]$Bytes = 32) {
    $buf = New-Object byte[] $Bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($buf)
    return [Convert]::ToBase64String($buf)
}

if (-not (Test-Path $EnvFile)) {
    $content = Get-Content $EnvExample -Raw
    $content = $content.Replace("CHANGE_ME_STRONG_DB_PASSWORD", (New-HexSecret 16))
    $content = $content.Replace("CHANGE_ME_STRONG_REDIS_PASSWORD", (New-HexSecret 16))
    $content = $content.Replace("CHANGE_ME_64_CHAR_HEX_JWT_SECRET", (New-HexSecret 32))
    $content = $content.Replace("CHANGE_ME_FERNET_OR_32BYTE_BASE64_KEY", (New-Base64Secret 32))
    $content = $content.Replace("CHANGE_ME_64_CHAR_HEX_HMAC_KEY", (New-HexSecret 32))
    Set-Content -Path $EnvFile -Value $content -Encoding utf8
    Write-Host "Generated .env with fresh cryptographic secrets."
} else {
    Write-Host ".env already exists; leaving unchanged."
}

Write-Host "Setup complete. Start services with .\scripts\start.ps1"
