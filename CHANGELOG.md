# Changelog

## [1.0.0] — 2026-12-16
### Added
- **Dual-Protocol Engine:** FastAPI + Uvicorn + WebSockets (`:8080`) paired with `pyftpdlib` background FTP bridge (`:2121`) sharing `~/Downloads/LocalDrop`.
- **1 MB Chunked Streaming:** Direct-to-disk async I/O (`aiofiles`) for multi-GB videos, ISOs, APKs, and ZIPs without RAM bloat.
- **PWA Web Share Target API:** Valid `manifest.json` (`share_target` accepting `*/*` via `POST /share-target`) and `sw.js` Service Worker for native Android/iOS System Share Sheet uploads.
- **Apple-Grade Glassmorphic UI:** Responsive Desktop Bento dashboard (QR pairing, drag-and-drop, MB/s speed bars, folder switcher, PIN & Device Trust controls) and touch-first Mobile view (live clipboard sync, instant download list).
- **Zero-Trust Security:** Path traversal sandbox, optional 4-digit PIN with constant-time check & sliding-window rate limiter (`HTTP 429`), one-tap device trust prompt, and strict CSP/security headers.
- **Windows Integration:** One-click `run.bat` launcher with terminal QR code + PowerShell helpers (`setup-firewall.ps1`, `map-network-drive.ps1`, `install-startup.ps1`).
- **Principal Documentation & CI/CD:** Complete `README.md`, `ARCHITECTURE.md`, `SECURITY.md`, `docs/01`–`04`, `SECURITY-AUDIT-REPORT.md`, MIT `LICENSE`, and GitHub Actions workflow.
