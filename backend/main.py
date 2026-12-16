"""LocalDrop FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.staticfiles import StaticFiles

from backend.api.routes import create_router
from backend.core.config import AppSettings
from backend.core.ftp_bridge import FTPBridge
from backend.core.ws_manager import ConnectionManager
from backend.security.guard import SecurityManager

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


def create_app() -> FastAPI:
    settings = AppSettings()
    security = SecurityManager(
        pin_enabled=settings.pin_enabled,
        pin=settings.pin,
        trust_mode=settings.trust_mode,
    )
    ftp_bridge = FTPBridge(host=settings.host, port=settings.ftp_port)
    ws_manager = ConnectionManager()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if settings.ftp_enabled:
            ftp_bridge.start(settings.shared_dir, security.pin_enabled, security.pin)
        yield
        ftp_bridge.stop()

    app = FastAPI(title="LocalDrop", version="1.0.0", lifespan=lifespan)

    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' data: blob:; "
            "style-src 'self' 'unsafe-inline'; "
            "connect-src 'self' ws: wss:;"
        )
        return response

    app.include_router(create_router(settings, security, ftp_bridge, ws_manager))

    if FRONTEND_DIR.exists():
        app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    cfg = AppSettings()
    uvicorn.run("backend.main:app", host=cfg.host, port=cfg.port, reload=False)
