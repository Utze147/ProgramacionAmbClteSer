from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from ..core.deps import get_current_user, require_roles
from ..db.database import get_db
from ..db.models import Usuario
from ..realtime.hub import realtime_hub
from ..schemas.prestamos import (
    ObservacionCreate,
    ObservacionOut,
    PrestamoCreate,
    PrestamoDevolucion,
    PrestamoOut,
    PrestamoResolucion,
)
from ..services.prestamos import (
    agregar_observacion_service,
    aprobar_prestamo_service,
    cancelar_prestamo_service,
    crear_prestamo_service,
    devolver_prestamo_service,
    listar_prestamos_service,
    obtener_prestamo_service,
    rechazar_prestamo_service,
)

router = APIRouter(prefix="/api/v1/prestamos", tags=["Préstamos y Resguardos"])


@router.get("", response_model=list[PrestamoOut])
def listar_prestamos(
    estado: str | None = None,
    usuario_id: int | None = Query(default=None, ge=1),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return listar_prestamos_service(db, current_user, estado=estado, usuario_id=usuario_id)


@router.get("/{prestamo_id}", response_model=PrestamoOut)
def obtener_prestamo(
    prestamo_id: int = Path(..., ge=1),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return obtener_prestamo_service(db, prestamo_id, current_user)


@router.post("", response_model=PrestamoOut, status_code=status.HTTP_201_CREATED)
async def solicitar_prestamo(
    datos: PrestamoCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prestamo, event_id = crear_prestamo_service(db, datos, current_user)
    await realtime_hub.broadcast(
        "prestamo.solicitado",
        {
            "prestamo_id": prestamo.id,
            "equipo_id": prestamo.equipo_id,
            "estado_equipo": prestamo.equipo.estado if prestamo.equipo else "pendiente",
            "usuario_id": prestamo.usuario_id,
        },
        target_user_id=prestamo.usuario_id,
        event_id=event_id,
    )
    return prestamo


@router.post("/{prestamo_id}/aprobar", response_model=PrestamoOut)
async def aprobar_prestamo(
    datos: PrestamoResolucion,
    prestamo_id: int = Path(..., ge=1),
    operador: Usuario = Depends(require_roles("laboratorista", "admin")),
    db: Session = Depends(get_db),
):
    prestamo, event_id = aprobar_prestamo_service(db, prestamo_id, datos, operador)
    await realtime_hub.broadcast(
        "prestamo.aprobado",
        {
            "prestamo_id": prestamo.id,
            "equipo_id": prestamo.equipo_id,
            "estado_equipo": "prestado",
            "usuario_id": prestamo.usuario_id,
        },
        target_user_id=prestamo.usuario_id,
        event_id=event_id,
    )
    return prestamo


@router.post("/{prestamo_id}/rechazar", response_model=PrestamoOut)
async def rechazar_prestamo(
    datos: PrestamoResolucion,
    prestamo_id: int = Path(..., ge=1),
    operador: Usuario = Depends(require_roles("laboratorista", "admin")),
    db: Session = Depends(get_db),
):
    prestamo, event_id = rechazar_prestamo_service(db, prestamo_id, datos, operador)
    await realtime_hub.broadcast(
        "prestamo.rechazado",
        {
            "prestamo_id": prestamo.id,
            "equipo_id": prestamo.equipo_id,
            "estado_equipo": "disponible",
            "usuario_id": prestamo.usuario_id,
        },
        target_user_id=prestamo.usuario_id,
        event_id=event_id,
    )
    return prestamo


@router.post("/{prestamo_id}/cancelar", response_model=PrestamoOut)
async def cancelar_prestamo(
    prestamo_id: int = Path(..., ge=1),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prestamo, event_id = cancelar_prestamo_service(db, prestamo_id, current_user)
    await realtime_hub.broadcast(
        "prestamo.cancelado",
        {
            "prestamo_id": prestamo.id,
            "equipo_id": prestamo.equipo_id,
            "estado_equipo": "disponible",
            "usuario_id": prestamo.usuario_id,
        },
        target_user_id=prestamo.usuario_id,
        event_id=event_id,
    )
    return prestamo


@router.post("/{prestamo_id}/devolver", response_model=PrestamoOut)
async def devolver_prestamo(
    datos: PrestamoDevolucion,
    prestamo_id: int = Path(..., ge=1),
    operador: Usuario = Depends(require_roles("laboratorista", "admin")),
    db: Session = Depends(get_db),
):
    prestamo, event_id = devolver_prestamo_service(db, prestamo_id, datos, operador)
    await realtime_hub.broadcast(
        "prestamo.devuelto",
        {
            "prestamo_id": prestamo.id,
            "equipo_id": prestamo.equipo_id,
            "estado_equipo": prestamo.equipo.estado if prestamo.equipo else "disponible",
            "usuario_id": prestamo.usuario_id,
        },
        target_user_id=prestamo.usuario_id,
        event_id=event_id,
    )
    return prestamo


@router.post(
    "/{prestamo_id}/observaciones",
    response_model=ObservacionOut,
    status_code=status.HTTP_201_CREATED,
)
def agregar_observacion(
    datos: ObservacionCreate,
    prestamo_id: int = Path(..., ge=1),
    operador: Usuario = Depends(require_roles("laboratorista", "admin")),
    db: Session = Depends(get_db),
):
    return agregar_observacion_service(db, prestamo_id, datos, operador)
