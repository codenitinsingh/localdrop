# Security Audit Report — LocalDrop

## 1. Secret & Git History Scan
- **Tool:** `gitleaks detect --source . -v`
- **Result:** `no leaks found` (0 secrets, 0 API keys, `.env` and `.venv/` excluded via `.gitignore`).

## 2. OWASP Top 10 & Zero-Trust Review
- **Path Traversal (`backend/security/guard.py`):** `sanitize_filename()` + `resolve_safe_path()` canonicalize all paths and verify `target.parent == base_dir.resolve()`.
- **Injection / Subprocess Safety:** No `shell=True` or dynamic shell execution anywhere in backend; SQLite/SQL not used.
- **XSS Prevention (`frontend/app.js`):** All dynamic filenames, clipboard text, and device info are rendered with `textContent` (never `innerHTML` with user-supplied data), backed by `Content-Security-Policy` headers.
- **Auth & Rate Limiting:** Optional 4-digit PIN (constant-time `secrets.compare_digest`) + One-Tap Device Trust approval + sliding-window rate limiter (5 attempts / 60s -> HTTP 429).
- **Resource Exhaustion (DoS):** 1 MB chunked streaming (`aiofiles`) prevents memory exhaustion on multi-GB file uploads.
