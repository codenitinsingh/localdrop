"""REST API and WebSocket routes for LocalDrop."""

from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import List, Optional

import aiofiles
from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field

from backend.core.config import AppSettings, generate_qr_svg
from backend.core.ftp_bridge import FTPBridge
from backend.core.ws_manager import ConnectionManager
from backend.security.guard import (
    SESSION_COOKIE_NAME,
    SecurityManager,
    is_localhost,
    resolve_safe_path,
    unique_target_path,
)

CHUNK_SIZE = 1024 * 1024  # 1 MB streaming chunks for minimal RAM usage


class PinVerifyRequest(BaseModel):
    pin: str = Field(..., min_length=4, max_length=4, pattern=r"^\d{4}$")


class TrustDecisionRequest(BaseModel):
    request_id: str = Field(..., min_length=4, max_length=64)
    approved: bool


class SettingsUpdateRequest(BaseModel):
    shared_dir: Optional[str] = None
    pin_enabled: Optional[bool] = None
    pin: Optional[str] = Field(default=None, pattern=r"^\d{4}$")
    trust_mode: Optional[bool] = None
    ftp_enabled: Optional[bool] = None


class ClipboardUpdateRequest(BaseModel):
    text: str = Field(..., max_length=50000)
    sender: str = Field(default="device", max_length=64)


def _file_metadata(path: Path) -> dict:
    stat = path.stat()
    mime, _ = mimetypes.guess_type(path.name)
    return {
        "name": path.name,
        "size": stat.st_size,
        "modified": stat.st_mtime,
        "mime": mime or "application/octet-stream",
    }


def list_shared_files(shared_dir: Path) -> List[dict]:
    if not shared_dir.exists():
        return []
    files = [p for p in shared_dir.iterdir() if p.is_file()]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return [_file_metadata(p) for p in files]


async def _stream_upload_to_disk(upload: UploadFile, dest: Path) -> dict:
    async with aiofiles.open(dest, "wb") as out_file:
        while True:
            chunk = await upload.read(CHUNK_SIZE)
            if not chunk:
                break
            await out_file.write(chunk)
    await upload.close()
    return _file_metadata(dest)


def create_router(
    settings: AppSettings,
    security: SecurityManager,
    ftp_bridge: FTPBridge,
    ws_manager: ConnectionManager,
) -> APIRouter:
    router = APIRouter()

    def build_info(local_host: bool) -> dict:
        mobile_url = settings.mobile_url
        data = {
            "lan_ip": settings.lan_ip,
            "port": settings.port,
            "mobile_url": mobile_url,
            "ftp_url": settings.ftp_url,
            "ftp_enabled": settings.ftp_enabled,
            "ftp_running": ftp_bridge.is_running,
            "ftp_error": ftp_bridge.last_error,
            "shared_dir": str(settings.shared_dir),
            "qr_svg": generate_qr_svg(mobile_url),
            "pin_enabled": security.pin_enabled,
            "trust_mode": security.trust_mode,
            "auth_required": security.auth_required,
            "is_localhost": local_host,
        }
        if local_host:
            data["pin"] = security.pin
        return data

    @router.get("/api/health")
    async def health() -> dict:
        return {"status": "ok", "version": "1.0.0"}

    @router.get("/api/info")
    async def get_info(request: Request) -> dict:
        client_host = request.client.host if request.client else None
        local_host = is_localhost(client_host)
        info = build_info(local_host)
        info["authenticated"] = security.is_request_authorized(request)
        return info

    @router.post("/api/auth/verify")
    async def verify_pin(payload: PinVerifyRequest, request: Request, response: Response) -> dict:
        client_ip = request.client.host if request.client else "unknown"
        token = security.verify_pin(payload.pin, client_ip)
        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=token,
            httponly=True,
            samesite="lax",
            max_age=86400,
        )
        return {"authenticated": True, "token": token}

    @router.post("/api/auth/request-trust")
    async def request_trust(request: Request) -> dict:
        client_ip = request.client.host if request.client else "unknown"
        ua = request.headers.get("User-Agent", "Mobile Device")
        req_id = security.create_trust_request(client_ip, ua)
        await ws_manager.broadcast(
            {
                "type": "trust_request",
                "request": {
                    "id": req_id,
                    "ip": client_ip,
                    "device": ua[:120],
                },
            }
        )
        return {"request_id": req_id, "status": "pending"}

    @router.get("/api/auth/trust-status/{request_id}")
    async def trust_status(request_id: str, response: Response) -> dict:
        req = security.pending_requests.get(request_id)
        if not req:
            raise HTTPException(status_code=404, detail="Trust request not found.")
        if req["status"] == "approved" and req["token"]:
            response.set_cookie(
                key=SESSION_COOKIE_NAME,
                value=req["token"],
                httponly=True,
                samesite="lax",
                max_age=86400,
            )
            return {"status": "approved", "token": req["token"]}
        return {"status": req["status"]}

    @router.post("/api/auth/trust-decision")
    async def trust_decision(payload: TrustDecisionRequest, request: Request) -> dict:
        client_host = request.client.host if request.client else None
        if not is_localhost(client_host):
            raise HTTPException(status_code=403, detail="Only Desktop host can approve devices.")
        req = security.resolve_trust_request(payload.request_id, payload.approved)
        await ws_manager.broadcast(
            {
                "type": "trust_resolved",
                "request_id": payload.request_id,
                "status": req["status"],
            }
        )
        return {"request_id": payload.request_id, "status": req["status"]}

    @router.post("/api/settings")
    async def update_settings(payload: SettingsUpdateRequest, request: Request) -> dict:
        client_host = request.client.host if request.client else None
        if not is_localhost(client_host):
            raise HTTPException(status_code=403, detail="Only Desktop host can modify settings.")

        folder_changed = False
        if payload.shared_dir is not None:
            candidate = Path(payload.shared_dir).expanduser().resolve()
            try:
                candidate.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                raise HTTPException(status_code=400, detail=f"Cannot access folder: {exc}") from exc
            settings.shared_dir = candidate
            folder_changed = True

        if payload.pin is not None:
            security.pin = payload.pin
        if payload.pin_enabled is not None:
            security.pin_enabled = payload.pin_enabled
        if payload.trust_mode is not None:
            security.trust_mode = payload.trust_mode
        if payload.ftp_enabled is not None:
            settings.ftp_enabled = payload.ftp_enabled

        if settings.ftp_enabled:
            ftp_bridge.start(settings.shared_dir, security.pin_enabled, security.pin)
        else:
            ftp_bridge.stop()

        if folder_changed:
            await ws_manager.broadcast(
                {
                    "type": "folder_changed",
                    "shared_dir": str(settings.shared_dir),
                    "files": list_shared_files(settings.shared_dir),
                }
            )

        await ws_manager.broadcast({"type": "info_updated", "info": build_info(False)})
        return build_info(True)

    @router.get("/api/files")
    async def get_files(request: Request) -> dict:
        security.require_authorized(request)
        return {"files": list_shared_files(settings.shared_dir)}

    @router.post("/api/upload")
    async def upload_files(request: Request, files: List[UploadFile] = File(...)) -> dict:
        security.require_authorized(request)
        saved: List[dict] = []
        for upload in files:
            dest = unique_target_path(settings.shared_dir, upload.filename or "upload.bin")
            meta = await _stream_upload_to_disk(upload, dest)
            saved.append(meta)
            await ws_manager.broadcast({"type": "file_added", "file": meta})
        return {"uploaded": saved}

    @router.post("/share-target")
    async def web_share_target(
        request: Request,
        files: Optional[List[UploadFile]] = File(default=None),
        title: Optional[str] = Form(default=None),
        text: Optional[str] = Form(default=None),
        url: Optional[str] = Form(default=None),
    ) -> RedirectResponse:
        security.require_authorized(request)
        if files:
            for upload in files:
                if not upload.filename:
                    continue
                dest = unique_target_path(settings.shared_dir, upload.filename)
                meta = await _stream_upload_to_disk(upload, dest)
                await ws_manager.broadcast({"type": "file_added", "file": meta})

        shared_parts = [p for p in (title, text, url) if p and p.strip()]
        if shared_parts:
            ws_manager.clipboard_text = "\n".join(shared_parts)
            await ws_manager.broadcast(
                {
                    "type": "clipboard_updated",
                    "text": ws_manager.clipboard_text,
                    "sender": "share-sheet",
                }
            )

        return RedirectResponse(url="/?shared=1", status_code=303)

    @router.get("/api/download/{filename}")
    async def download_file(filename: str, request: Request) -> FileResponse:
        security.require_authorized(request)
        target = resolve_safe_path(settings.shared_dir, filename)
        if not target.exists() or not target.is_file():
            raise HTTPException(status_code=404, detail="File not found.")
        return FileResponse(path=target, filename=target.name, media_type="application/octet-stream")

    @router.delete("/api/files/{filename}")
    async def delete_file(filename: str, request: Request) -> dict:
        security.require_authorized(request)
        target = resolve_safe_path(settings.shared_dir, filename)
        if not target.exists() or not target.is_file():
            raise HTTPException(status_code=404, detail="File not found.")
        target.unlink()
        await ws_manager.broadcast({"type": "file_removed", "filename": target.name})
        return {"deleted": target.name}

    @router.get("/api/clipboard")
    async def get_clipboard(request: Request) -> dict:
        security.require_authorized(request)
        return {"text": ws_manager.clipboard_text}

    @router.post("/api/clipboard")
    async def update_clipboard(payload: ClipboardUpdateRequest, request: Request) -> dict:
        security.require_authorized(request)
        ws_manager.clipboard_text = payload.text
        await ws_manager.broadcast(
            {
                "type": "clipboard_updated",
                "text": payload.text,
                "sender": payload.sender,
            }
        )
        return {"text": ws_manager.clipboard_text}

    @router.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        client_host = websocket.client.host if websocket.client else None
        local_host = is_localhost(client_host)
        if not local_host and security.auth_required:
            token = (
                websocket.cookies.get(SESSION_COOKIE_NAME)
                or websocket.query_params.get("token")
            )
            if not token or token not in security.trusted_tokens:
                await websocket.close(code=4401)
                return

        await ws_manager.connect(websocket)
        try:
            await websocket.send_json(
                {
                    "type": "init",
                    "files": list_shared_files(settings.shared_dir),
                    "clipboard": ws_manager.clipboard_text,
                    "info": build_info(local_host),
                }
            )
            while True:
                data = await websocket.receive_json()
                if data.get("type") == "clipboard":
                    text = str(data.get("text", ""))[:50000]
                    ws_manager.clipboard_text = text
                    await ws_manager.broadcast(
                        {
                            "type": "clipboard_updated",
                            "text": text,
                            "sender": data.get("sender", "device"),
                        }
                    )
        except WebSocketDisconnect:
            ws_manager.disconnect(websocket)
        except Exception:
            ws_manager.disconnect(websocket)

    return router
