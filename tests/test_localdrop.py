"""Automated QA and security tests for LocalDrop."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.security.guard import SecurityManager, resolve_safe_path, sanitize_filename


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("LOCALDROP_DIR", str(tmp_path))
    monkeypatch.setenv("LOCALDROP_FTP_ENABLED", "false")
    monkeypatch.setenv("LOCALDROP_PIN_ENABLED", "false")
    monkeypatch.setenv("LOCALDROP_TRUST_MODE", "false")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_security_headers(client: TestClient) -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"


def test_info_returns_qr_svg(client: TestClient) -> None:
    res = client.get("/api/info")
    assert res.status_code == 200
    data = res.json()
    assert "<svg" in data["qr_svg"]
    assert data["port"] == 8080


def test_path_traversal_blocked(tmp_path: Path) -> None:
    assert sanitize_filename("../../Windows/System32/cmd.exe") == "cmd.exe"
    resolved = resolve_safe_path(tmp_path, "../secret.txt")
    assert resolved.parent == tmp_path.resolve()


def test_upload_list_download_delete_and_duplicate(client: TestClient) -> None:
    res1 = client.post("/api/upload", files={"files": ("hello.txt", b"first", "text/plain")})
    assert res1.status_code == 200
    assert res1.json()["uploaded"][0]["name"] == "hello.txt"

    # Duplicate upload should create collision-free filename
    res2 = client.post("/api/upload", files={"files": ("hello.txt", b"second", "text/plain")})
    assert res2.status_code == 200
    assert res2.json()["uploaded"][0]["name"] == "hello (1).txt"

    listing = client.get("/api/files").json()["files"]
    names = {f["name"] for f in listing}
    assert {"hello.txt", "hello (1).txt"}.issubset(names)

    dl = client.get("/api/download/hello.txt")
    assert dl.status_code == 200
    assert dl.content == b"first"

    deleted = client.delete("/api/files/hello.txt")
    assert deleted.status_code == 200


def test_pwa_web_share_target(client: TestClient) -> None:
    res = client.post(
        "/share-target",
        files={"files": ("shared_photo.jpg", b"\xff\xd8\xff\xe0", "image/jpeg")},
        data={"text": "https://example.com"},
        follow_redirects=False,
    )
    assert res.status_code == 303
    assert res.headers["location"] == "/?shared=1"

    files = client.get("/api/files").json()["files"]
    assert any(f["name"] == "shared_photo.jpg" for f in files)
    assert client.get("/api/clipboard").json()["text"] == "https://example.com"


def test_pin_verification_and_rate_limit() -> None:
    sec = SecurityManager(pin_enabled=True, pin="4829")
    token = sec.verify_pin("4829", "192.168.1.50")
    assert len(token) > 16

    for _ in range(5):
        with pytest.raises(Exception):
            sec.verify_pin("0000", "192.168.1.99")

    # 6th attempt within window must trigger HTTP 429
    with pytest.raises(Exception) as exc:
        sec.verify_pin("4829", "192.168.1.99")
    assert getattr(exc.value, "status_code", None) == 429


def test_websocket_live_sync(client: TestClient) -> None:
    with client.websocket_connect("/ws") as ws:
        init_msg = ws.receive_json()
        assert init_msg["type"] == "init"

        client.post("/api/clipboard", json={"text": "OTP 918273", "sender": "pc"})
        event = ws.receive_json()
        assert event["type"] == "clipboard_updated"
        assert event["text"] == "OTP 918273"
