"""Real-time WebSocket connection manager and shared clipboard state."""

from __future__ import annotations

from typing import List

from fastapi import WebSocket


class ConnectionManager:
    """Manages active WebSocket clients and broadcasts live sync events."""

    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []
        self.clipboard_text: str = ""

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict) -> None:
        stale: List[WebSocket] = []
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception:
                stale.append(connection)
        for conn in stale:
            self.disconnect(conn)
