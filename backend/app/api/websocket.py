"""
WebSocket Layer — Layer 1

ConnectionManager maintains the list of active connections and handles
broadcasting. The WS endpoint seeds new clients and stays alive until
they disconnect.

All mutations (acknowledge / resolve) go through the REST API, which
calls manager.broadcast() after committing — keeping WS read-only and
the REST layer authoritative.
"""

import json
import logging
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.services import incident_service
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(tags=["WebSocket"])


# ---------------------------------------------------------------------------
# Connection Manager
# ---------------------------------------------------------------------------

class ConnectionManager:
    """
    Tracks all active WebSocket connections and broadcasts JSON messages.

    A single global instance (manager) is shared across the application.
    FastAPI routes import it directly to call broadcast().
    """

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.append(ws)
        logger.info("WS client connected. Total connections: %d", len(self._connections))

    def disconnect(self, ws: WebSocket) -> None:
        self._connections.remove(ws)
        logger.info("WS client disconnected. Total connections: %d", len(self._connections))

    async def broadcast(self, event: str, data: Any) -> None:
        """
        Send a JSON envelope { "event": event, "data": data } to every
        connected client. Dead connections are removed silently.
        """
        if not self._connections:
            return

        message = json.dumps({"event": event, "data": data}, default=str)
        dead: list[WebSocket] = []

        for ws in self._connections:
            try:
                await ws.send_text(message)
            except Exception:
                # Client disconnected mid-broadcast — mark for removal
                dead.append(ws)

        for ws in dead:
            self._connections.remove(ws)

    @property
    def active_connections(self) -> int:
        return len(self._connections)


# Global instance — imported by the incidents router to broadcast events
manager = ConnectionManager()


# ---------------------------------------------------------------------------
# WebSocket endpoint
# ---------------------------------------------------------------------------

@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    """
    Single WebSocket endpoint for the dashboard live feed.

    On connect:
      1. Accept the connection and register it.
      2. Open a short-lived DB session to fetch the last N incidents.
      3. Send them as an "init" event so the dashboard populates immediately.

    While connected:
      - Keeps the connection alive waiting for client disconnect.
      - The server never expects messages from the client (read-only feed).

    On disconnect:
      - Silently removes the client from the broadcast list.
    """
    await manager.connect(ws)

    try:
        # Seed the new client with recent incidents
        async with AsyncSessionLocal() as db:
            recent = await incident_service.get_recent_incidents(
                db, limit=settings.ws_initial_incidents_count
            )

        # Serialize to dicts for JSON — model_dump handles datetime → str
        await ws.send_text(
            json.dumps(
                {
                    "event": "init",
                    "data": [r.model_dump(mode="json") for r in recent],
                },
                default=str,
            )
        )

        # Keep alive — wait for disconnect (we never read client messages)
        while True:
            await ws.receive_text()

    except WebSocketDisconnect:
        manager.disconnect(ws)

    except Exception as exc:
        logger.error("WS error: %s", exc)
        manager.disconnect(ws)
