# Security Policy — LocalDrop

See [docs/03-SECURITY-THREAT-MODEL.md](docs/03-SECURITY-THREAT-MODEL.md) for the full STRIDE threat model.

## Built-In Zero-Trust Controls
- **Path Traversal Sandbox:** Every upload, download, and delete filename is sanitized (`sanitize_filename`) and canonicalized (`Path.resolve()`) strictly inside the configured shared folder.
- **Optional 4-Digit Session PIN & One-Tap Device Trust:** Toggleable directly from the Desktop dashboard (`127.0.0.1` only). Remote LAN clients receive `401` until verified via PIN or approved by the Desktop host.
- **Brute-Force Rate Limiting:** Sliding-window rate limiter blocks >5 failed PIN attempts per IP within 60 seconds (`HTTP 429`).
- **Security Headers:** Enforces `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and `Content-Security-Policy`.
- **Zero-Memory-Bloat Streaming:** Files stream to/from disk in 1 MB chunks, preventing OOM DoS on multi-GB transfers.
