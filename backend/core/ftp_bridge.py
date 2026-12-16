"""Optional background FTP server bridge using pyftpdlib."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Optional

from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import ThreadedFTPServer


class FTPBridge:
    """Runs an FTP server on port 2121 pointing to the shared LocalDrop folder."""

    def __init__(self, host: str = "0.0.0.0", port: int = 2121) -> None:
        self.host = host
        self.port = port
        self._server: Optional[ThreadedFTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self.last_error: Optional[str] = None

    @property
    def is_running(self) -> bool:
        return self._server is not None and self._thread is not None and self._thread.is_alive()

    def start(self, shared_dir: Path, pin_enabled: bool = False, pin: str = "") -> None:
        with self._lock:
            self.stop()
            try:
                authorizer = DummyAuthorizer()
                if pin_enabled and pin:
                    authorizer.add_user("localdrop", pin, str(shared_dir), perm="elradfmwMT")
                else:
                    authorizer.add_anonymous(str(shared_dir), perm="elradfmwMT")

                handler = FTPHandler
                handler.authorizer = authorizer
                handler.banner = "LocalDrop FTP Bridge ready."

                self._server = ThreadedFTPServer((self.host, self.port), handler)
                self._thread = threading.Thread(
                    target=self._server.serve_forever,
                    name="LocalDrop-FTP",
                    daemon=True,
                )
                self._thread.start()
                self.last_error = None
            except OSError as exc:
                self._server = None
                self._thread = None
                self.last_error = str(exc)

    def stop(self) -> None:
        if self._server is not None:
            try:
                self._server.close_all()
            except Exception:
                pass
            self._server = None
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        self._thread = None
