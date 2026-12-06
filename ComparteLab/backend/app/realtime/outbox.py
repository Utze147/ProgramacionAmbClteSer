import json
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.logging import logger
from ..db.models import EventoOutbox


def registrar_evento_outbox(
    db: Session,
    tipo_evento: str,
    payload: dict[str, Any],
    event_id: str | None = None,
) -> EventoOutbox:
    """Registra un evento de dominio en la tabla outbox con garantía de idempotencia."""
    resolved_id = event_id or str(uuid4())
    existente = db.scalar(
        select(EventoOutbox).where(EventoOutbox.event_id == resolved_id)
    )
    if existente is not None:
        return existente

    evento = EventoOutbox(
        event_id=resolved_id,
        tipo_evento=tipo_evento,
        payload_json=json.dumps(payload, ensure_ascii=False, default=str),
        estado="pendiente",
        intentos=0,
    )
    db.add(evento)
    return evento


def procesar_evento_individual(
    db: Session,
    evento: EventoOutbox,
    max_retries: int = 3,
    simular_falla: bool = False,
) -> EventoOutbox:
    """Procesa un evento outbox de forma idempotente (sin reprocesar si ya está procesado)."""
    if evento.estado == "procesado":
        return evento

    evento.intentos += 1
    try:
        if simular_falla:
            raise RuntimeError("Falla simulada en consumidor asíncrono.")

        payload = json.loads(evento.payload_json)
        evento.estado = "procesado"
        evento.procesado_en = datetime.now(UTC)
        evento.ultimo_error = None
        logger.info(
            "Evento outbox procesado",
            extra={
                "extra_data": {
                    "event_id": evento.event_id,
                    "tipo_evento": evento.tipo_evento,
                    "intentos": evento.intentos,
                    "keys": list(payload.keys()),
                }
            },
        )
    except Exception as exc:
        evento.ultimo_error = str(exc)[:240]
        evento.estado = "fallido" if evento.intentos >= max_retries else "pendiente"
        logger.warning(
            "Error procesando evento outbox",
            extra={
                "extra_data": {
                    "event_id": evento.event_id,
                    "intentos": evento.intentos,
                    "estado": evento.estado,
                }
            },
        )

    db.commit()
    db.refresh(evento)
    return evento


def procesar_lote_outbox(db: Session, max_retries: int = 3, limit: int = 25) -> int:
    """Procesa un lote de eventos pendientes en el outbox y retorna la cantidad procesada."""
    pendientes = list(
        db.scalars(
            select(EventoOutbox)
            .where(EventoOutbox.estado == "pendiente")
            .order_by(EventoOutbox.id.asc())
            .limit(limit)
        ).all()
    )
    procesados = 0
    for evento in pendientes:
        res = procesar_evento_individual(db, evento, max_retries=max_retries)
        if res.estado == "procesado":
            procesados += 1
    return procesados
