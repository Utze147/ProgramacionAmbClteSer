import asyncio
import json

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.deps import require_roles
from ..core.security import decode_access_token
from ..db.database import get_db
from ..db.models import EventoOutbox, Usuario
from ..realtime.hub import realtime_hub
from ..realtime.outbox import procesar_lote_outbox

router = APIRouter(tags=["Tiempo Real y Eventos"])


@router.websocket("/ws/inventario")
async def websocket_inventario(
    websocket: WebSocket,
    token: str = Query(...),
):
    """Canal WebSocket autenticado por JWT para sincronización en tiempo real."""
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
        rol = str(payload.get("rol", "estudiante"))
    except Exception:
        await websocket.close(code=4401)
        return

    client = await realtime_hub.connect_ws(websocket, user_id=user_id, rol=rol)
    try:
        await websocket.send_text(
            json.dumps(
                {
                    "tipo": "conexion.establecida",
                    "datos": {"user_id": user_id, "salas": sorted(client.salas)},
                }
            )
        )
        while True:
            mensaje = await websocket.receive_text()
            if mensaje.strip().lower() == "ping":
                await websocket.send_text(json.dumps({"tipo": "pong"}))
    except WebSocketDisconnect:
        await realtime_hub.disconnect_ws(client)
    except Exception:
        await realtime_hub.disconnect_ws(client)


@router.get("/api/v1/eventos/stream")
async def sse_eventos(
    token: str = Query(...),
):
    """Flujo unidireccional Server-Sent Events (SSE) para notificaciones de laboratorio."""
    decode_access_token(token)

    async def event_generator():
        queue = await realtime_hub.subscribe_sse()
        try:
            yield "event: conectado\ndata: {\"status\": \"ok\"}\n\n"
            while True:
                try:
                    evento = await asyncio.wait_for(queue.get(), timeout=20.0)
                    yield f"event: {evento['tipo']}\ndata: {json.dumps(evento, ensure_ascii=False)}\n\n"
                except TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            await realtime_hub.unsubscribe_sse(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/api/v1/eventos/outbox")
def listar_outbox(
    limit: int = Query(default=30, ge=1, le=100),
    _: Usuario = Depends(require_roles("laboratorista", "admin")),
    db: Session = Depends(get_db),
):
    eventos = list(
        db.scalars(
            select(EventoOutbox).order_by(EventoOutbox.id.desc()).limit(limit)
        ).all()
    )
    return [
        {
            "id": ev.id,
            "event_id": ev.event_id,
            "tipo_evento": ev.tipo_evento,
            "estado": ev.estado,
            "intentos": ev.intentos,
            "ultimo_error": ev.ultimo_error,
            "creado_en": ev.creado_en,
            "procesado_en": ev.procesado_en,
        }
        for ev in eventos
    ]


@router.post("/api/v1/eventos/outbox/procesar")
def disparar_procesamiento_outbox(
    _: Usuario = Depends(require_roles("admin", "laboratorista")),
    db: Session = Depends(get_db),
):
    procesados = procesar_lote_outbox(db)
    return {"procesados": procesados}
