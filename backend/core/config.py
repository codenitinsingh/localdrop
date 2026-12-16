"""Configuration, LAN IP auto-detection, and QR code utilities."""

from __future__ import annotations

import io
import os
import socket
from pathlib import Path

import qrcode
import qrcode.image.svg


def get_default_shared_dir() -> Path:
    """Return default Windows Downloads/LocalDrop directory and ensure it exists."""
    env_dir = os.getenv("LOCALDROP_DIR", "").strip()
    target = Path(env_dir).expanduser() if env_dir else Path.home() / "Downloads" / "LocalDrop"
    target.mkdir(parents=True, exist_ok=True)
    return target.resolve()


def get_local_ip() -> str:
    """Detect the PC's active LAN IPv4 address without making external requests."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    finally:
        sock.close()

    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            candidate = info[4][0]
            if candidate and not candidate.startswith("127."):
                return candidate
    except OSError:
        pass

    return "127.0.0.1"


def generate_qr_svg(url: str) -> str:
    """Generate a compact inline SVG QR code for the given URL."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode("utf-8")


def print_qr_terminal(url: str) -> None:
    """Print an ASCII QR code to the terminal for one-click run.bat pairing."""
    qr = qrcode.QRCode(border=1)
    qr.add_data(url)
    qr.make(fit=True)
    qr.print_ascii(invert=True)


class AppSettings:
    """Runtime settings for LocalDrop."""

    def __init__(self) -> None:
        self.host: str = os.getenv("LOCALDROP_HOST", "0.0.0.0")
        self.port: int = int(os.getenv("LOCALDROP_PORT", "8080"))
        self.ftp_port: int = int(os.getenv("LOCALDROP_FTP_PORT", "2121"))
        self.ftp_enabled: bool = os.getenv("LOCALDROP_FTP_ENABLED", "true").lower() in ("1", "true", "yes")
        self.shared_dir: Path = get_default_shared_dir()
        self.pin_enabled: bool = os.getenv("LOCALDROP_PIN_ENABLED", "false").lower() in ("1", "true", "yes")
        self.pin: str = os.getenv("LOCALDROP_PIN", "").strip()
        self.trust_mode: bool = os.getenv("LOCALDROP_TRUST_MODE", "false").lower() in ("1", "true", "yes")

    @property
    def lan_ip(self) -> str:
        return get_local_ip()

    @property
    def mobile_url(self) -> str:
        return f"http://{self.lan_ip}:{self.port}"

    @property
    def ftp_url(self) -> str:
        return f"ftp://{self.lan_ip}:{self.ftp_port}"
