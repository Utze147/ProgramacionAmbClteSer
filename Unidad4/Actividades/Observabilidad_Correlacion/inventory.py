import os

from fastapi import FastAPI, Header, HTTPException, Request

from telemetry import (
    CorrelationMiddleware,
    get_or_create_correlation_id,
    log_event,
)

app = FastAPI(title="U4.4 - Inventory Service")
app.add_middleware(CorrelationMiddleware, service_name="inventory")

CATALOGO_EQUIPOS = {
    "EQ-1": {"id": "EQ-1", "nombre": "Multímetro Fluke", "disponible": True},
    "EQ-2": {"id": "EQ-2", "nombre": "Osciloscopio Tektronix", "disponible": True},
}


def verificar_equipo(equipo_id: str, correlation_id: str) -> dict:
    simular_falla = os.getenv("SIMULAR_FALLA", "0").strip() == "1"
    if simular_falla:
        log_event(
            level="ERROR",
            service="inventory",
            event="inventory_connection_error",
            correlation_id=correlation_id,
            equipo_id=equipo_id,
            reason="Fallo de conexión con el servicio de inventario (SIMULAR_FALLA=1)",
        )
        raise ConnectionError("inventory_connection_error: fallo de red/conexión en inventario")

    equipo = CATALOGO_EQUIPOS.get(equipo_id)
    if not equipo:
        raise LookupError("Equipo no encontrado en inventario")

    log_event(
        level="INFO",
        service="inventory",
        event="inventory_check_ok",
        correlation_id=correlation_id,
        equipo_id=equipo_id,
    )
    return equipo


@app.get("/inventario/{equipo_id}")
def consultar_equipo(
    equipo_id: str,
    request: Request,
    x_correlation_id: str | None = Header(default=None),
):
    corr_id = getattr(request.state, "correlation_id", None) or get_or_create_correlation_id(
        x_correlation_id
    )
    try:
        equipo = verificar_equipo(equipo_id, corr_id)
        return {"correlation_id": corr_id, "equipo": equipo}
    except ConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "inventory_connection_error", "message": str(exc), "correlation_id": corr_id},
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "equipo_no_encontrado", "message": str(exc), "correlation_id": corr_id},
        )