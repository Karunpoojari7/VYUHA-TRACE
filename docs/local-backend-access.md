# VYUHA TRACE — Laptop-Hosted Backend Access Guide

The VYUHA TRACE FastAPI backend and supporting services run on your Windows laptop via Docker Compose ([docker-compose.yml](../infrastructure/docker-compose.yml)) and are **not** deployed to a public cloud.

---

## 1. Actual Service Port Bindings (Verified)
From `infrastructure/docker-compose.yml`:
- **`vyuha-backend` (FastAPI)**: Bound strictly to **`127.0.0.1:8000:8000`**
- **`vyuha-postgres` (PostgreSQL + PostGIS)**: `internal_net` only (no host port published)
- **`vyuha-redis` (Redis)**: `internal_net` only (no host port published)
- **`vyuha-celery-worker` (Celery)**: `internal_net` + `egress_net` (no host port published)
- **Ollama**: Accessed from containers via `host.docker.internal` (no public exposure)

Start and check the backend stack from `<repo-root>`:
```powershell
docker compose -f .\infrastructure\docker-compose.yml up -d
docker compose -f .\infrastructure\docker-compose.yml ps
```

---

## 2. Access Scenarios

### Scenario A — Local Laptop Testing
Access FastAPI directly on the host:
- Health check: `http://127.0.0.1:8000/health`
```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health"
```

### Scenario B — Android Emulator Access
The Android Emulator maps host loopback `127.0.0.1` to `10.0.2.2`.
- Default `API_BASE_URL` in `mobile/lib/core/config/app_config.dart`:
  `http://10.0.2.2:8000/api/v1`
- Permitted by `network_security_config.xml` (`10.0.2.2` only).
- Build/run command:
  ```powershell
  Set-Location "<repo-root>\mobile"
  $env:Path = "C:\src\flutter\bin;$env:Path"
  flutter run
  ```

### Scenario C — Physical Android Device over USB (`adb reverse`)
1. Enable **USB Debugging** on the Android phone and connect via USB.
2. Forward port `8000` from phone loopback to laptop `127.0.0.1:8000`:
   ```powershell
   adb devices
   adb reverse tcp:8000 tcp:8000
   ```
3. Build with `localhost`:
   ```powershell
   Set-Location "<repo-root>\mobile"
   $env:Path = "C:\src\flutter\bin;$env:Path"
   flutter build apk --debug --dart-define=API_BASE_URL=http://localhost:8000/api/v1
   ```

### Scenario D — Same-Wi-Fi Device Access (HTTPS Required)
Because `mobile/lib/core/config/app_config.dart` (`AppConfig.validateTransportSecurity()`) and `network_security_config.xml` **reject cleartext HTTP** for non-loopback IPs (such as `192.168.x.x`), same-Wi-Fi access must terminate **HTTPS** on a local reverse proxy (e.g., Caddy or Nginx on the laptop) forwarding to `127.0.0.1:8000`, using a trusted certificate.
- Keep `vyuha-postgres`, `vyuha-redis`, `vyuha-celery-worker`, and Ollama bound locally; never expose them to the LAN.
- Restrict Windows Defender Firewall to allow inbound HTTPS (`443` or chosen TLS port) only on the **Private** network profile and only from your local subnet.

### Scenario E — Remote Authorized Device Access via Private VPN (Tailscale)
For authorized mobile devices outside your home/office Wi-Fi without exposing your laptop to the public internet:
1. Install **Tailscale** on both your Windows laptop and the Android device, signed into the same private tailnet.
2. Enable **Tailscale HTTPS** (`tailscale cert` or `tailscale serve`) on the laptop to terminate TLS for your MagicDNS hostname and proxy to `http://127.0.0.1:8000`:
   ```powershell
   tailscale serve --bg http://127.0.0.1:8000
   ```
   (Verify your exact Tailscale MagicDNS URL with `tailscale status` / `tailscale serve status`.)
3. Update backend `ALLOWED_ORIGINS` in `.env` if needed for web clients, and restart `vyuha-backend`.
4. Build the release APK with your real `https://` Tailscale MagicDNS URL:
   ```powershell
   flutter build apk --release --dart-define=API_BASE_URL=https://<your-laptop-hostname>.<your-tailnet>.ts.net/api/v1
   ```

---

## 3. Windows Firewall & Security Checklist
- Keep `127.0.0.1:8000:8000` in `infrastructure/docker-compose.yml` so FastAPI is not exposed on `0.0.0.0` directly.
- Never open ports `5432` (PostgreSQL), `6379` (Redis), or `11434` (Ollama) in Windows Firewall.
- Require JWT authentication on all protected endpoints; verify user isolation and RBAC remain active.
