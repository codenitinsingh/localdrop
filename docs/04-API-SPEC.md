# 04 — API & WebSocket Specification (LocalDrop)

## 1. REST Endpoints
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check (`{"status":"ok","version":"1.0.0"}`) |
| `GET` | `/api/info` | Returns LAN IP, port, URL, inline SVG QR code, `shared_dir`, FTP status/port, security mode (`pin_enabled`, `trust_mode`), and client auth status. |
| `POST` | `/api/auth/verify` | Body: `{"pin":"1234"}` -> Validates PIN (rate-limited), sets `localdrop_session` cookie, returns `{"authenticated":true,"token":"..."}`. |
| `POST` | `/api/auth/request-trust` | Mobile requests one-tap approval; Desktop receives WS `trust_request` and approves/denies via `POST /api/auth/trust-decision`. |
| `POST` | `/api/settings` | Localhost/authenticated Desktop updates `shared_dir`, `pin_enabled`, `pin`, `trust_mode`, or `ftp_enabled`. |
| `GET` | `/api/files` | Lists files in `shared_dir` (`name`, `size`, `modified`, `mime`). |
| `POST` | `/api/upload` | Streams `multipart/form-data` files in 1 MB chunks to `shared_dir`. Broadcasts `file_added` over WS. |
| `POST` | `/share-target` | PWA Web Share Target endpoint (`multipart/form-data`, `*/*`). Saves shared files & redirects to `/?shared=1`. |
| `GET` | `/api/download/{filename}` | Streams file from `shared_dir` with `Content-Disposition: attachment`. |
| `DELETE` | `/api/files/{filename}` | Deletes file from `shared_dir` and broadcasts `file_removed`. |
| `GET` / `POST` | `/api/clipboard` | Gets or updates shared clipboard text and broadcasts `clipboard_updated`. |

## 2. WebSocket Events (`/ws`)
- `init`: Sent on connect with current `files`, `clipboard`, `info`.
- `file_added`: `{"type":"file_added","file":{...}}`
- `file_removed`: `{"type":"file_removed","filename":"..."}`
- `clipboard_updated`: `{"type":"clipboard_updated","text":"...","sender":"..."}`
- `folder_changed`: `{"type":"folder_changed","shared_dir":"..."}`
- `trust_request` / `trust_resolved`: Real-time one-tap device approval flow.
