# LocalDrop

Ultra-lightweight, zero-configuration **Local Wi-Fi File Transfer & Sync Dashboard** for Windows Desktop and Android/iOS phones — no native mobile app required.

## Tech Stack & Resource Budget
- **Backend:** Python 3.9+ (`uv`), **FastAPI + Uvicorn + WebSockets + `pyftpdlib` + `qrcode`** (~35–45 MB idle RAM)
- **Frontend:** Pure **HTML5 + Vanilla CSS + ES6 JS + PWA Service Worker** (~45 KB total, zero `node_modules`)
- **Streaming:** 1 MB chunked disk I/O (`aiofiles`) — supports multi-GB videos, ISOs, APKs, and ZIPs with <5 MB buffer RAM

## Architecture Flow
```mermaid
flowchart LR
    subgraph Phone["Mobile (Android / iOS)"]
        Share["System Share Sheet\n(Share -> LocalDrop)"]
        PWA["LocalDrop PWA"]
    end
    subgraph PC["Windows PC (0.0.0.0)"]
        HTTP["FastAPI + Uvicorn (:8080)"]
        WS["WebSocket /ws"]
        FTP["pyftpdlib FTP Bridge (:2121)"]
        Folder[("Downloads/LocalDrop")]
    end
    Share -->|"POST /share-target"| HTTP
    PWA <-->|"Live Sync + Clipboard"| WS
    HTTP -->|"1 MB Chunk Stream"| Folder
    FTP --> Folder
```

## 3-Step Quickstart
1. **Launch:** Double-click `run.bat` (auto-creates `.venv` via `uv`, prints your mobile LAN URL + terminal QR code, and opens `http://127.0.0.1:8080`).
2. **Pair Phone:** Scan the QR code on the Desktop UI with your phone's camera (on the same Wi-Fi/hotspot).
3. **Install Share Sheet (PWA):** In Chrome (Android) or Safari (iOS), tap **Add to Home Screen**. Any file shared via **Share -> LocalDrop** uploads straight to your PC.

## Folder Structure
- `backend/` — FastAPI app (`api/routes.py`, `core/config.py`, `core/ftp_bridge.py`, `core/ws_manager.py`, `security/guard.py`)
- `frontend/` — Apple-grade glassmorphic UI + PWA (`index.html`, `styles.css`, `app.js`, `manifest.json`, `sw.js`)
- `scripts/` — Windows helpers (`setup-firewall.ps1`, `map-network-drive.ps1`, `install-startup.ps1`)
- `tests/` — Automated pytest suite for security, chunked uploads, clipboard, and WebSockets
- `docs/` — Engineering specs (`01-ARCHITECTURE.md` to `04-API-SPEC.md`)

## Windows Firewall Troubleshooting (Ports `8080` & `2121`)
If your phone cannot reach `http://<LAN_IP>:8080` or `ftp://<LAN_IP>:2121`:
1. Ensure your PC Wi-Fi profile is set to **Private** (not Public).
2. Run PowerShell as Administrator and execute:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\setup-firewall.ps1
   ```
3. To open the shared FTP folder in Windows Explorer:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\map-network-drive.ps1
   ```
