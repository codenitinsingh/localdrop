# 01 — Architecture & Resource Budget (LocalDrop)

## 1. System Overview
**LocalDrop** is an ultra-lightweight, zero-configuration Local Wi-Fi File Transfer & Sync Dashboard enabling instant bidirectional file transfers, live clipboard sync, and mobile OS Share Sheet uploads between a Windows PC and Android/iOS devices over LAN/hotspot without any native mobile app.

## 2. Tech Stack & Resource Budget
| Layer | Technology | Rationale | RAM / Bundle Budget |
| :--- | :--- | :--- | :--- |
| **Backend HTTP/WS** | Python 3.9+ (`uv`), FastAPI, Uvicorn | Async chunked streaming, native WebSockets, minimal overhead | ~35–45 MB idle RAM |
| **FTP Bridge** | `pyftpdlib` (threaded daemon) | Standard FTP on port `2121` pointing to same shared folder | ~8 MB additional RAM |
| **QR Generator** | `qrcode` (SVG + terminal ASCII) | Zero-dependency inline SVG QR & terminal pairing | <1 MB |
| **Frontend & PWA** | Vanilla HTML5, CSS3, ES6 JS, Service Worker | Zero-JS-build, zero `node_modules`, instant load | ~45 KB total assets |
| **Storage** | Direct Windows Filesystem (`~/Downloads/LocalDrop`) | 1 MB chunked streaming to disk; supports multi-GB files | <5 MB per active stream |

## 3. System Architecture Diagram
```mermaid
flowchart LR
    subgraph Mobile["Mobile (Android / iOS)"]
        ShareSheet["OS Share Sheet\n(Gallery / WhatsApp / Files)"]
        PWA["LocalDrop PWA\n(manifest.json + sw.js)"]
        FTPClient["Legacy FTP Client"]
    end

    subgraph WindowsPC["Windows PC (0.0.0.0)"]
        FastAPI["FastAPI + Uvicorn (:8080)\nREST + Chunked Stream + WS"]
        Security["Zero-Trust Guard\n(PIN + Device Trust + Path Sandbox)"]
        FTP["pyftpdlib Bridge (:2121)"]
        Disk[("Target Folder\n~/Downloads/LocalDrop")]
        DesktopUI["Desktop Glassmorphic UI\n(QR + Drag&Drop + Controls)"]
    end

    ShareSheet -->|"POST /share-target\n(multipart/form-data)"| PWA
    PWA -->|"HTTP Upload / Download"| Security
    PWA <-->|"WebSocket /ws\n(Live File List + Clipboard)"| FastAPI
    DesktopUI <-->|"WebSocket /ws"| FastAPI
    Security --> FastAPI
    FastAPI -->|"1 MB Chunk Stream"| Disk
    FTPClient -->|"FTP :2121"| FTP
    FTP --> Disk
```

## 4. Data Flow
1. **Discovery & Pairing:** Backend detects primary LAN IPv4 (via UDP socket probe to `8.8.8.8:80` with fallback to `socket.gethostname()`), serves `http://<LAN_IP>:8080`, and renders an inline SVG QR code on the Desktop UI + terminal ASCII QR in `run.bat`.
2. **Zero-Config Upload / Download:** Files are streamed in 1 MB chunks (`aiofiles`) directly to/from disk. Memory stays flat even for 10+ GB videos or ISOs.
3. **Live Sync:** Any upload, delete, folder change, or clipboard update broadcasts a JSON event over `/ws` to all connected Desktop and Mobile clients.
4. **PWA Share Sheet:** Installing the dashboard to mobile Home Screen registers `share_target` (`POST /share-target`, `enctype="multipart/form-data"`, `files: */*`). `sw.js` intercepts the POST or forwards it to `/api/upload` and redirects back to `/?shared=1`.
