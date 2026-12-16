# LocalDrop — Zero-Config Local Wi-Fi File Transfer, PWA Share Sheet & FTP Sync

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Uvicorn%20%2B%20WS-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PWA](https://img.shields.io/badge/PWA-Web%20Share%20Target-5A0FC8?style=flat-square&logo=pwa&logoColor=white)](https://developer.mozilla.org/en-US/docs/Web/Manifest/share_target)
[![Version](https://img.shields.io/badge/Version-1.0.0%20(2%20Updates)-blue?style=flat-square)](CHANGELOG.md)
[![Build](https://img.shields.io/badge/Tests-7%2F7%20Passing-10B981?style=flat-square)](.github/workflows/ci-cd.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B?style=flat-square)](LICENSE)

> **Researched, Architected & Built by Nitin Singh**

---

## 1. Introduction & Research Background

Transferring multi-gigabyte videos, APKs, ZIP archives, RAW photos, or quick clipboard links between a **Windows PC** and **Android/iOS phones** on the same Wi-Fi network usually forces users into one of three bad trade-offs:
1. Installing bloated third-party native mobile apps full of ads and telemetry.
2. Uploading private files through cloud servers (Google Drive / WhatsApp / Telegram), wasting bandwidth and exposing personal data.
3. Dealing with manual IP configuration, FTP credential setups, or RAM crashes when uploading large files in browser-based tools.

**LocalDrop** solves all three with a **Zero-Bloat, Zero-Configuration Dual-Protocol Architecture**:
- **Zero Mobile App:** Runs as an installable **Progressive Web App (PWA)** using the **Web Share Target API** (`*/*`), so tapping **Share → LocalDrop** in Android/iOS Gallery, WhatsApp, or Files streams media straight to your PC.
- **Zero Memory Bloat:** Streams uploads and downloads in **1 MB async disk chunks (`aiofiles`)**, keeping RAM flat (~35–45 MB idle) even during 10+ GB transfers.
- **Dual-Protocol Access:** Runs **HTTP + WebSockets (`:8080`)** and a **background FTP Bridge (`:2121`)** pointing to the exact same Windows folder (`~/Downloads/LocalDrop`).

---

## 2. Tech Stack & Languages Used

| Layer | Technology / Language | Where Used | Why It Was Chosen |
| :--- | :--- | :--- | :--- |
| **Backend API & WS** | **Python 3.9+**, **FastAPI**, **Uvicorn** | `backend/main.py`, `backend/api/routes.py` | Async request handling, native WebSockets, OpenAPI typing, minimal memory footprint |
| **Chunked Disk I/O** | **`aiofiles`**, **`python-multipart`** | `backend/api/routes.py` | Non-blocking 1 MB chunked file streaming directly to disk without buffering multi-GB files in RAM |
| **FTP Bridge** | **`pyftpdlib`** | `backend/core/ftp_bridge.py` | Lightweight threaded FTP server (`:2121`) for Windows Explorer network mapping & legacy FTP clients |
| **QR Pairing** | **`qrcode`** | `backend/core/config.py` | Generates inline SVG QR codes for the Desktop UI and ASCII QR codes in `run.bat` |
| **Frontend & PWA** | **HTML5**, **CSS3**, **Vanilla ES6 JS**, **Service Worker** | `frontend/*` | ~45 KB total assets, zero `node_modules`, zero bundler overhead, Apple-grade glassmorphism |
| **Windows Automation** | **Batch (`.bat`)**, **PowerShell (`.ps1`)** | `run.bat`, `scripts/*.ps1` | One-click `uv` environment setup, firewall rule provisioning, Explorer FTP mount, Startup shortcut |
| **QA & Security** | **`pytest`**, **`httpx`**, **`gitleaks`** | `tests/test_localdrop.py`, `.github/workflows/ci-cd.yml` | Automated unit/WebSocket/security tests and pre-push secret scanning |

---

## 3. Live Demo, GIF & UI Screenshots

### Desktop Dashboard (1280×800)
*Glassmorphic two-column Bento UI showing Drag-and-Drop transfer zone, Shared Files list, Scannable QR Code pairing, Live Clipboard Sync, Target Folder Switcher, and Security/FTP Host Controls:*

![LocalDrop Desktop Dashboard](docs/media/desktop-dashboard.png)

### Mobile Dashboard (412×915)
*Touch-first single-column responsive view with instant upload, live-synced shared files, and two-way clipboard:*

![LocalDrop Mobile Dashboard](docs/media/mobile-dashboard.png)

### Working Demo GIF
> *To add a live animated screen recording, drop a `demo.gif` file inside `docs/media/demo.gif`.*

![LocalDrop Working Demo](docs/media/demo.gif)

---

## 4. System Architecture, Mindmap, Wireframe & User Flow

### Feature & Module Mindmap
```mermaid
mindmap
  root((LocalDrop))
    Dual-Protocol Engine
      FastAPI + Uvicorn (:8080)
      WebSockets (/ws)
      pyftpdlib FTP Bridge (:2121)
      1 MB Chunked Streaming
    Mobile PWA & Share Sheet
      manifest.json (share_target */*)
      Service Worker (sw.js)
      Share -> LocalDrop
    UI & Live Sync
      Desktop Glassmorphic Bento
      Mobile Touch-First View
      Two-Way Clipboard Sync
      Auto LAN IPv4 + QR Code
    Zero-Trust Security
      Path Traversal Sandbox
      Optional 4-Digit Session PIN
      One-Tap Device Trust Prompt
      Rate Limiting (HTTP 429)
```

### End-to-End System Architecture
```mermaid
flowchart TD
    subgraph Mobile["Mobile Phone (Android / iOS)"]
        ShareSheet["OS Share Sheet\n(Gallery / WhatsApp / Files)"]
        MobilePWA["LocalDrop PWA\n(manifest.json + sw.js)"]
        FTPClient["Legacy FTP Client"]
    end

    subgraph PC["Windows PC (0.0.0.0)"]
        FastAPI["FastAPI + Uvicorn (:8080)\nREST + 1 MB Chunked Stream"]
        WS["WebSocket Manager (/ws)"]
        Guard["Zero-Trust Guard\n(PIN + Device Trust + Path Sandbox)"]
        FTP["pyftpdlib Bridge (:2121)"]
        Disk[("Target Save Folder\n~/Downloads/LocalDrop")]
        DesktopUI["Desktop Dashboard\n(QR + Drag&Drop + Host Controls)"]
    end

    ShareSheet -->|"POST /share-target\n(multipart/form-data)"| FastAPI
    MobilePWA <-->|"HTTP Upload / Download"| Guard
    Guard --> FastAPI
    MobilePWA <-->|"Live Events"| WS
    DesktopUI <-->|"Live Events"| WS
    FastAPI <--> WS
    FastAPI -->|"1 MB Async Chunks"| Disk
    FTPClient -->|"FTP :2121"| FTP
    FTP --> Disk
```

### Complete User Flow (Pairing, Share Sheet & Live Sync)
```mermaid
sequenceDiagram
    actor User
    participant PC as Windows PC (run.bat)
    participant Phone as Mobile Browser / PWA
    participant Server as LocalDrop FastAPI + WS

    User->>PC: Double-click run.bat
    PC->>Server: Start Uvicorn (:8080) + FTP (:2121)
    PC-->>User: Open http://127.0.0.1:8080 & show QR Code
    User->>Phone: Scan QR Code on same Wi-Fi
    Phone->>Server: GET /api/info + WS /ws
    User->>Phone: Tap "Add to Home Screen" (installs PWA)
    User->>Phone: Gallery -> Share -> LocalDrop
    Phone->>Server: POST /share-target (1 MB chunked stream)
    Server-->>PC: WS broadcast {type: "file_added"}
    Note over PC,Phone: File appears instantly in ~/Downloads/LocalDrop & Desktop UI
```

### Wireframe & UI Architecture
```text
+------------------------------------------------------------------------------+
| [Logo] LocalDrop — Zero-config LAN & Share Sheet Sync   (● Live Sync) (FTP)  |
+------------------------------------+-----------------------------------------+
|  +------------------------------+  |  +-----------------------------------+  |
|  |   ⚡ Drop files to send      |  |  |  Scan to Pair Phone    [Copy URL] |  |
|  |   Multi-GB streamed to disk  |  |  |         +---------------+         |  |
|  |       [ Choose Files ]       |  |  |         |   [QR CODE]   |         |  |
|  +------------------------------+  |  |         +---------------+         |  |
|  |  Active Upload Queue (% MB/s)|  |  |      http://192.168.x.x:8080     |  |
|  +------------------------------+  |  |      FTP: ftp://192.168.x.x:2121  |  |
|                                    |  +-----------------------------------+  |
|  +------------------------------+  |  +-----------------------------------+  |
|  |  Shared Files     [Refresh]  |  |  |  Live Clipboard Sync       [Copy] |  |
|  |  • video.mp4   [DL] [Delete] |  |  |  [ Paste links / OTPs here...   ] |  |
|  |  • build.apk   [DL] [Delete] |  |  |  [        Sync Clipboard        ] |  |
|  +------------------------------+  |  +-----------------------------------+  |
|                                    |  +-----------------------------------+  |
|                                    |  |  Host Controls (Localhost Only)   |  |
|                                    |  |  Folder: [Downloads\LocalDrop][Set]|  |
|                                    |  |  [ ] Require 4-Digit PIN          |  |
|                                    |  |  [ ] One-Tap Device Trust Prompt  |  |
|                                    |  |  [x] Background FTP Bridge (:2121)|  |
|                                    |  +-----------------------------------+  |
+------------------------------------+-----------------------------------------+
```

---

## 5. Step-by-Step Installation & Setup

### Prerequisites
- **Windows 10 / 11**
- **Python 3.9+** (or **`uv`** — recommended for ~1s environment setup)

### Installation Commands
1. **Clone the repository:**
   ```powershell
   git clone https://github.com/codenitinsingh/localdrop.git
   cd localdrop
   ```

2. **(Optional) Configure custom environment variables:**
   ```powershell
   copy config\.env.example .env
   ```
   Edit `.env` if you want to customize `LOCALDROP_PORT` (`8080`), `LOCALDROP_FTP_PORT` (`2121`), `LOCALDROP_DIR`, or enable `LOCALDROP_PIN_ENABLED=true`.

3. **Create the virtual environment and install dependencies (automated by `run.bat`, or manually via `uv`):**
   ```powershell
   uv venv .venv
   uv pip install --python .venv\Scripts\python.exe -e ".[dev]"
   ```

4. **Open Windows Defender Firewall ports (`8080` & `2121`) for your Private Wi-Fi network:**
   Run PowerShell as **Administrator**:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\setup-firewall.ps1
   ```

5. **(Optional) Run the automated test suite:**
   ```powershell
   .venv\Scripts\pytest.exe -v
   ```

---

## 6. How to Run & Usage

### 1. One-Click Launch (Windows)
Double-click **`run.bat`** (or run `.\run.bat` in terminal). It automatically:
- Creates/syncs `.venv`
- Detects your active LAN IPv4 address (e.g., `192.168.31.26`)
- Prints your Mobile URL, FTP URL, and an **ASCII QR Code** in the terminal
- Opens **`http://127.0.0.1:8080`** in your default browser

### 2. Pair Your Phone & Enable System Share Sheet
1. Ensure your phone is on the **same Wi-Fi or hotspot** as your Windows PC.
2. Scan the QR code on the Desktop UI with your phone's camera.
3. In **Chrome (Android)** or **Safari (iOS)**, tap **Add to Home Screen** to install the **LocalDrop PWA**.
4. Open **Gallery / WhatsApp / Files**, select any video, photo, APK, or ZIP, tap **Share → LocalDrop** — it streams straight to `~/Downloads/LocalDrop` on your PC.

### 3. Windows File Explorer & Startup Helpers
- **Open FTP Bridge in Windows Explorer:**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\scripts\map-network-drive.ps1
  ```
- **Auto-start LocalDrop on Windows login:**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\scripts\install-startup.ps1
  ```

---

## 7. Update & Iteration History

| Version | Update # | Milestone / Changes | Key Issues Resolved |
| :--- | :---: | :--- | :--- |
| **v1.0.0** | `#1` | Core FastAPI + WebSocket engine, `pyftpdlib` FTP bridge, 1 MB chunked disk streaming, PWA `share_target`, Glassmorphic UI, PIN/Trust security, Windows scripts, 7/7 pytest tests, Gitleaks scan | Fixed `setuptools` flat-layout discovery (`[tool.setuptools.packages.find]`) |
| **v1.0.1** | `#2` | Principal System Architect GitHub documentation, live Desktop & Mobile UI screenshots (`docs/media/`), Mermaid Mindmap/Architecture/Sequence diagrams, MIT `LICENSE`, and `CHANGELOG.md` | Added full visual onboarding & installation clarity for developers and end-users |

---

## 8. Conclusion & Future Scope

**LocalDrop** delivers native-speed, zero-cloud, privacy-first LAN file and clipboard synchronization in under 45 MB of RAM with zero mobile app installation.

### Future Scope
- **mDNS (`localdrop.local`) Discovery:** Optional Zeroconf broadcasting so devices can connect via `http://localdrop.local:8080` even if the router IP changes.
- **Folder ZIP Streaming:** On-the-fly streaming ZIP archive download for multi-file selections.
- **Self-Signed Local HTTPS Mode:** Optional local CA cert generation for browsers requiring HTTPS for strict PWA Share Sheet testing on all iOS versions.

---

<p align="center">
  <strong>Researched, Architected & Built by Nitin Singh</strong> • Licensed under the <a href="LICENSE">MIT License</a>
</p>
