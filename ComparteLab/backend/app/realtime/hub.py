import asyncio
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import WebSocket


@dataclass(eq=False)
class WSClient:
    websocket: WebSocket
    user_id: int
    rol: str
    salas: set[str] = field(default_factory=set)


class RealtimeHub:
    """Gestor centralizado de conexiones WebSocket y suscriptores SSE."""

    def __init__(self) -> None:
        self._ws_clients: set[WSClient] = set()
        self._sse_queues: set[asyncio.Queue[dict[str, Any]]] = set()
        self._lock = asyncio.Lock()

    async def connect_ws(self, websocket: WebSocket, user_id: int, rol: str) -> WSClient:
        await websocket.accept()
        salas = {"catalogo", f"usuario:{user_id}"}
        if rol in ("laboratorista", "admin"):
            salas.add("operadores")
        client = WSClient(websocket=websocket, user_id=user_id, rol=rol, salas=salas)
        async with self._lock:
            self._ws_clients.add(client)
        return client

    async def disconnect_ws(self, client: WSClient) -> None:
        async with self._lock:
            self._ws_clients.discard(client)

    async def subscribe_sse(self) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        async with self._lock:
            self._sse_queues.add(queue)
        return queue

    async def unsubscribe_sse(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        async with self._lock:
            self._sse_queues.discard(queue)

    async def broadcast(
        self,
        tipo_evento: str,
        datos: dict[str, Any],
        target_user_id: int | None = None,
        solo_operadores: bool = False,
        event_id: str | None = None,
    ) -> dict[str, Any]:
        envelope = {
            "event_id": event_id or str(uuid4()),
            "tipo": tipo_evento,
            "timestamp": datetime.now(UTC).isoformat(),
            "datos": datos,
        }
        payload_text = json.dumps(envelope, ensure_ascii=False, default=str)

        async with self._lock:
            ws_snapshot = list(self._ws_clients)
            sse_snapshot = list(self._sse_queues)

        stale_clients: list[WSClient] = []
        for client in ws_snapshot:
            if solo_operadores and "operadores" not in client.salas:
                continue
            if (
                target_user_id is not None
                and client.user_id != target_user_id
                and "operadores" not in client.salas
            ):
                continue
            try:
                await client.websocket.send_text(payload_text)
            except Exception:
                stale_clients.append(client)

        if stale_clients:
            async with self._lock:
                for client in stale_clients:
                    self._ws_clients.discard(client)

        for queue in sse_snapshot:
            try:
                queue.put_nowait(envelope)
            except asyncio.QueueFull:
                pass

        return envelope

    @property
    def active_connections_count(self) -> int:
        return len(self._ws_clients)


realtime_hub = RealtimeHub()
