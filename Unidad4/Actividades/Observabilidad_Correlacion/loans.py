import os

from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel

from inventory import verificar_equipo
from telemetry import (
    CorrelationMiddleware,
    get_metrics_snapshot,
    get_or_create_correlation_id,
    log_event,
    record_error,
)

app = FastAPI(title="U4.4 - Loans & Observability API")
app.add_middleware(CorrelationMiddleware, service_name="loans")

STORAGE_AVAILABLE = True
PRESTAMOS_REGISTRADOS: list[dict] = []


class SolicitudPrestamo(BaseModel):
    equipo_id: str
    solicitante: str


def set_storage_available(disponible: bool) -> None:
    global STORAGE_AVAILABLE
    STORAGE_AVAILABLE = disponible


def guardar_prestamo_en_storage(registro: dict, correlation_id: str) -> None:
    storage_down = (not STORAGE_AVAILABLE) or (
        os.getenv("SIMULAR_STORAGE_DOWN", "0").strip() == "1"
    )
    if storage_down:
        record_error(
            error_type="storage_unavailable",
            correlation_id=correlation_id,
            detail="Almacenamiento de préstamos no disponible",
        )
        raise TimeoutError("storage_unavailable: almacenamiento de préstamos no disponible")

    PRESTAMOS_REGISTRADOS.append(registro)
    log_event(
        level="INFO",
        service="loans",
        event="loan_persisted",
        correlation_id=correlation_id,
        prestamo_id=registro["id"],
    )


@app.get("/metrics")
def metrics():
    return get_metrics_snapshot()


@app.post("/prestamos", status_code=201)
def crear_prestamo(
    body: SolicitudPrestamo,
    request: Request,
    x_correlation_id: str | None = Header(default=None),
):
    corr_id = getattr(request.state, "correlation_id", None) or get_or_create_correlation_id(
        x_correlation_id
    )

    # 1. Consultar inventario propagando correlation_id
    try:
        equipo = verificar_equipo(body.equipo_id, corr_id)
    except ConnectionError as exc:
        record_error(
            error_type="inventory_connection_error",
            correlation_id=corr_id,
            detail=str(exc),
        )
        raise HTTPException(
            status_code=503,
            detail={
                "error": "inventory_connection_error",
                "message": "No fue posible conectar con el inventario",
                "correlation_id": corr_id,
            },
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "equipo_no_encontrado",
                "message": str(exc),
                "correlation_id": corr_id,
            },
        )

    # 2. Persistir préstamo en almacenamiento
    registro = {
        "id": len(PRESTAMOS_REGISTRADOS) + 1,
        "equipo_id": equipo["id"],
        "equipo": equipo["nombre"],
        "solicitante": body.solicitante,
        "correlation_id": corr_id,
    }
    try:
        guardar_prestamo_en_storage(registro, corr_id)
    except TimeoutError:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "storage_unavailable",
                "message": "El almacenamiento de préstamos no está disponible",
                "correlation_id": corr_id,
            },
        )

    return {"correlation_id": corr_id, "prestamo": registro}