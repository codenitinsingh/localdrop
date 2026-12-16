"""Zero-Trust security utilities: path sandboxing, session PIN, device trust, and rate limiting."""

from __future__ import annotations

import re
import secrets
import time
from collections import defaultdict
from pathlib import Path
from typing import Dict, Optional, Set

from fastapi import HTTPException, Request

INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
SESSION_COOKIE_NAME = "localdrop_session"


def sanitize_filename(raw_name: str) -> str:
    """Strip directory traversal and unsafe characters from an uploaded or requested filename."""
    if not raw_name:
        raise HTTPException(status_code=400, detail="Filename cannot be empty.")

    # Handle both POSIX and Windows separators before taking basename
    name = raw_name.replace("\\", "/").split("/")[-1].strip()
    name = INVALID_FILENAME_CHARS.sub("_", name)

    if not name or name in (".", ".."):
        raise HTTPException(status_code=400, detail="Invalid filename.")

    return name[:240]


def resolve_safe_path(base_dir: Path, raw_name: str) -> Path:
    """Resolve a filename strictly inside base_dir, blocking path traversal."""
    safe_name = sanitize_filename(raw_name)
    root = base_dir.resolve()
    target = (root / safe_name).resolve()

    if target.parent != root:
        raise HTTPException(status_code=403, detail="Access denied: path escapes shared directory.")

    return target


def unique_target_path(base_dir: Path, raw_name: str) -> Path:
    """Return a collision-free Path inside base_dir for incoming uploads."""
    candidate = resolve_safe_path(base_dir, raw_name)
    if not candidate.exists():
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    counter = 1
    while counter < 10000:
        next_path = (base_dir.resolve() / f"{stem} ({counter}){suffix}").resolve()
        if next_path.parent != base_dir.resolve():
            raise HTTPException(status_code=403, detail="Invalid target path.")
        if not next_path.exists():
            return next_path
        counter += 1

    raise HTTPException(status_code=409, detail="Too many duplicate filenames.")


def is_localhost(client_host: Optional[str]) -> bool:
    """Return True if the request originates from the local Windows host."""
    return client_host in ("127.0.0.1", "::1", "localhost")


class SecurityManager:
    """Manages optional 4-digit PIN auth, one-tap device trust, and brute-force rate limiting."""

    def __init__(self, pin_enabled: bool = False, pin: str = "", trust_mode: bool = False) -> None:
        self.pin_enabled: bool = pin_enabled
        self.pin: str = pin if (len(pin) == 4 and pin.isdigit()) else f"{secrets.randbelow(10000):04d}"
        self.trust_mode: bool = trust_mode
        self.trusted_tokens: Set[str] = set()
        self.pending_requests: Dict[str, dict] = {}
        self._failed_attempts: Dict[str, list[float]] = defaultdict(list)

    @property
    def auth_required(self) -> bool:
        return self.pin_enabled or self.trust_mode

    def check_rate_limit(self, client_ip: str, max_attempts: int = 5, window_seconds: int = 60) -> None:
        """Enforce sliding-window rate limiting on PIN verification."""
        now = time.monotonic()
        recent = [ts for ts in self._failed_attempts[client_ip] if now - ts < window_seconds]
        self._failed_attempts[client_ip] = recent
        if len(recent) >= max_attempts:
            raise HTTPException(
                status_code=429,
                detail="Too many failed PIN attempts. Please wait 60 seconds.",
            )

    def record_failed_attempt(self, client_ip: str) -> None:
        self._failed_attempts[client_ip].append(time.monotonic())

    def verify_pin(self, candidate_pin: str, client_ip: str) -> str:
        """Verify 4-digit PIN with constant-time comparison and issue a session token."""
        self.check_rate_limit(client_ip)
        if not secrets.compare_digest(candidate_pin.strip(), self.pin):
            self.record_failed_attempt(client_ip)
            raise HTTPException(status_code=401, detail="Invalid 4-digit PIN.")

        token = secrets.token_urlsafe(32)
        self.trusted_tokens.add(token)
        return token

    def create_trust_request(self, client_ip: str, user_agent: str) -> str:
        """Create a pending device trust request for Desktop approval."""
        req_id = secrets.token_hex(8)
        self.pending_requests[req_id] = {
            "id": req_id,
            "ip": client_ip,
            "device": user_agent[:120],
            "status": "pending",
            "token": None,
            "created_at": time.time(),
        }
        return req_id

    def resolve_trust_request(self, req_id: str, approved: bool) -> dict:
        """Approve or deny a pending mobile device trust request."""
        req = self.pending_requests.get(req_id)
        if not req:
            raise HTTPException(status_code=404, detail="Trust request not found.")
        if approved:
            token = secrets.token_urlsafe(32)
            self.trusted_tokens.add(token)
            req["status"] = "approved"
            req["token"] = token
        else:
            req["status"] = "denied"
        return req

    def extract_token(self, request: Request) -> Optional[str]:
        return (
            request.cookies.get(SESSION_COOKIE_NAME)
            or request.headers.get("X-LocalDrop-Token")
            or request.query_params.get("token")
        )

    def is_request_authorized(self, request: Request) -> bool:
        """Localhost is always authorized; remote LAN devices require a valid token if auth is enabled."""
        client_host = request.client.host if request.client else None
        if is_localhost(client_host):
            return True
        if not self.auth_required:
            return True
        token = self.extract_token(request)
        return bool(token and token in self.trusted_tokens)

    def require_authorized(self, request: Request) -> None:
        if not self.is_request_authorized(request):
            raise HTTPException(status_code=401, detail="Authentication required.")
