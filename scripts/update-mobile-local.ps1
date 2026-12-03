# VYUHA TRACE — Repeatable Local Backend + Physical Android APK Update Script
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$MobileDir = Join-Path $RootDir "mobile"
$ComposeFile = Join-Path $RootDir "infrastructure\docker-compose.yml"
$EnvFile = Join-Path $RootDir ".env"
$ApkPath = Join-Path $MobileDir "build\app\outputs\flutter-apk\app-debug.apk"
$ApiBaseUrl = "http://127.0.0.1:8000/api/v1"
$HealthUrl = "http://127.0.0.1:8000/health"
$PackageId = "com.vyuhatrace.mobile"

Write-Host "[1/9] Verifying project directory..."
if (-not (Test-Path $MobileDir) -or -not (Test-Path $ComposeFile)) {
    throw "Project directory incomplete at $RootDir"
}

Write-Host "[2/9] Checking Docker availability..."
docker info | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Docker Desktop is not running. Start Docker Desktop and retry."
}

Write-Host "[3/9] Starting existing backend stack (preserving volumes and .env)..."
if (-not (Test-Path $EnvFile)) {
    throw "Missing $EnvFile. Copy .env.example to .env and configure secrets first."
}
Push-Location $RootDir
try {
    docker compose -f infrastructure/docker-compose.yml --env-file .env up -d
    if ($LASTEXITCODE -ne 0) { throw "docker compose up failed" }
} finally {
    Pop-Location
}

Write-Host "[4/9] Waiting for FastAPI health endpoint ($HealthUrl)..."
$healthy = $false
for ($i = 1; $i -le 20; $i++) {
    try {
        $resp = Invoke-RestMethod -Uri $HealthUrl -TimeoutSec 3
        if ($resp.status -eq "healthy") {
            $healthy = $true
            Write-Host "      Backend healthy: $($resp.service) v$($resp.version)"
            break
        }
    } catch {
        Start-Sleep -Seconds 2
    }
}
if (-not $healthy) {
    throw "Backend did not become healthy at $HealthUrl"
}

Write-Host "[5/9] Checking ADB availability..."
$adbCmd = Get-Command adb -ErrorAction SilentlyContinue
if (-not $adbCmd) {
    $fallbackAdb = Join-Path $env:LOCALAPPDATA "Android\Sdk\platform-tools\adb.exe"
    if (Test-Path $fallbackAdb) {
        $adbExe = $fallbackAdb
    } else {
        Write-Warning "ADB not found. Skipping device checks, reverse, and install."
        $adbExe = $null
    }
} else {
    $adbExe = $adbCmd.Source
}

$deviceReady = $false
if ($adbExe) {
    Write-Host "[6/9] Checking for authorized Android device..."
    $devOut = & $adbExe devices -l
    $devOut | ForEach-Object { Write-Host "      $_" }
    $authorizedLines = $devOut | Where-Object { $_ -match "\sdevice(\s|$)" }
    if ($authorizedLines) {
        $deviceReady = $true
        Write-Host "[7/9] Configuring ADB reverse tcp:8000 -> tcp:8000..."
        & $adbExe reverse tcp:8000 tcp:8000
        & $adbExe reverse --list
    } else {
        Write-Warning "No authorized Android device detected. Connect phone with USB debugging enabled."
    }
}

Write-Host "[8/9] Building Flutter debug APK with API_BASE_URL=$ApiBaseUrl..."
if ($env:Path -notlike "*C:\src\flutter\bin*" -and (Test-Path "C:\src\flutter\bin")) {
    $env:Path = "C:\src\flutter\bin;$env:Path"
}
if (-not $env:JAVA_TOOL_OPTIONS) {
    $env:JAVA_TOOL_OPTIONS = "-Djava.net.preferIPv4Stack=true"
}
Push-Location $MobileDir
try {
    flutter pub get
    if ($LASTEXITCODE -ne 0) { throw "flutter pub get failed" }
    flutter build apk --debug --dart-define="API_BASE_URL=$ApiBaseUrl"
    if ($LASTEXITCODE -ne 0) { throw "flutter build apk failed" }
} finally {
    Pop-Location
}

if (-not (Test-Path $ApkPath)) {
    throw "Expected APK not found at $ApkPath"
}
$apkInfo = Get-Item $ApkPath
Write-Host "      APK ready: $($apkInfo.FullName) ($([math]::Round($apkInfo.Length / 1MB, 2)) MB)"

if ($deviceReady -and $adbExe) {
    Write-Host "[9/9] Installing APK and launching $PackageId..."
    & $adbExe install -r $ApkPath
    if ($LASTEXITCODE -ne 0) {
        throw "adb install failed (if a signing conflict occurred, review existing install before uninstalling)"
    }
    & $adbExe shell monkey -p $PackageId -c android.intent.category.LAUNCHER 1
    Write-Host "Done! VYUHA TRACE launched on your physical Android device."
} else {
    Write-Host "[9/9] Skipped install/launch (no authorized ADB device). Connect phone and re-run."
}
