# 03 — Security & Threat Model (LocalDrop)

## 1. Threat Model (STRIDE)
| Threat | Vector | Mitigation |
| :--- | :--- | :--- |
| **Spoofing / Unauthorized LAN Access** | Untrusted device on shared/public Wi-Fi accesses `http://<ip>:8080` | Toggleable **4-digit Session PIN** + **One-Tap Device Trust Approval** modal on Desktop; `HttpOnly; SameSite=Lax` session cookie + `X-LocalDrop-Token`. |
| **Brute-Force PIN Guessing** | Automated requests to `/api/auth/verify` | Sliding-window **rate limiter** (max 5 failed attempts per IP per 60 seconds -> HTTP `429`). |
| **Path Traversal** | Crafted filename (`../../Windows/System32/evil.dll`) in upload or download | `sanitize_filename()` strips directory components & null bytes; `Path.resolve()` verified to be strictly inside `shared_dir`. |
| **Command Injection** | Malicious folder path or filename passed to OS | No `shell=True` or string-interpolated subprocesses; `subprocess.run([...])` with argument arrays only. |
| **XSS via Filenames / Clipboard** | `<script>` in uploaded filename or clipboard text | Frontend renders all dynamic text via `textContent` (never `innerHTML` with untrusted strings) + strict CSP header. |
| **DoS via Huge Payloads** | Multi-GB upload exhausting RAM | 1 MB chunked streaming directly to disk (`aiofiles`); RAM usage remains <5 MB per transfer. |

## 2. Security Headers
Every HTTP response includes:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: no-referrer`
- `Content-Security-Policy: default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; connect-src 'self' ws: wss:`
