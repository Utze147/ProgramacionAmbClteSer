import time

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..db.database import get_db
from ..db.models import Equipo, EventoOutbox, Prestamo
from ..realtime.hub import realtime_hub

router = APIRouter(tags=["Observabilidad y Salud"])

START_TIME = time.monotonic()


class MetricsRegistry:
    def __init__(self) -> None:
        self.total_requests = 0
        self.total_errors_5xx = 0
        self.total_errors_4xx = 0


metrics_registry = MetricsRegistry()


@router.get("/health")
def health(db: Session = Depends(get_db)):
    settings = get_settings()
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    return {
        "status": "ok" if db_ok else "degraded",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "database": "connected" if db_ok else "disconnected",
        "uptime_seconds": round(time.monotonic() - START_TIME, 2),
    }


@router.get("/ready")
def ready(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"ready": True}


@router.get("/metrics")
def metrics(db: Session = Depends(get_db)):
    equipos_total = db.scalar(select(func.count(Equipo.id))) or 0
    prestamos_activos = (
        db.scalar(
            select(func.count(Prestamo.id)).where(
                Prestamo.estado.in_(["pendiente", "aprobado"])
            )
        )
        or 0
    )
    outbox_pendientes = (
        db.scalar(
            select(func.count(EventoOutbox.id)).where(
                EventoOutbox.estado == "pendiente"
            )
        )
        or 0
    )
    return {
        "http_requests_total": metrics_registry.total_requests,
        "http_errors_4xx_total": metrics_registry.total_errors_4xx,
        "http_errors_5xx_total": metrics_registry.total_errors_5xx,
        "websocket_connections_active": realtime_hub.active_connections_count,
        "equipos_total": equipos_total,
        "prestamos_activos": prestamos_activos,
        "outbox_pendientes": outbox_pendientes,
    }
