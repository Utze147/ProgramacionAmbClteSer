from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from ..core.deps import get_current_user, require_roles
from ..db.database import get_db
from ..db.models import Usuario
from ..realtime.hub import realtime_hub
from ..schemas.catalogo import (
    EquipoCreate,
    EquipoOut,
    EquipoUpdate,
    LaboratorioCreate,
    LaboratorioOut,
    PaginatedEquiposOut,
)
from ..services.catalogo import (
    actualizar_equipo_service,
    crear_equipo_service,
    crear_laboratorio_service,
    eliminar_equipo_service,
    listar_equipos_service,
    listar_laboratorios_service,
    obtener_equipo_service,
)

router = APIRouter(prefix="/api/v1", tags=["Catálogo de Laboratorios y Equipos"])


@router.get("/laboratorios", response_model=list[LaboratorioOut])
def listar_laboratorios(
    _: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return listar_laboratorios_service(db)


@router.post(
    "/laboratorios",
    response_model=LaboratorioOut,
    status_code=status.HTTP_201_CREATED,
)
def crear_laboratorio(
    datos: LaboratorioCreate,
    _: Usuario = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return crear_laboratorio_service(db, datos)


@router.get("/equipos", response_model=PaginatedEquiposOut[EquipoOut])
def listar_equipos(
    estado: str | None = None,
    tipo: str | None = None,
    laboratorio_id: int | None = Query(default=None, ge=1),
    buscar: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = listar_equipos_service(
        db,
        estado=estado,
        tipo=tipo,
        laboratorio_id=laboratorio_id,
        buscar=buscar,
        limit=limit,
        offset=offset,
    )
    return PaginatedEquiposOut(items=items, total=total, limit=limit, offset=offset)


@router.get("/equipos/{equipo_id}", response_model=EquipoOut)
def obtener_equipo(
    equipo_id: int = Path(..., ge=1),
    _: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return obtener_equipo_service(db, equipo_id)


@router.post(
    "/equipos",
    response_model=EquipoOut,
    status_code=status.HTTP_201_CREATED,
)
async def crear_equipo(
    datos: EquipoCreate,
    _: Usuario = Depends(require_roles("laboratorista", "admin")),
    db: Session = Depends(get_db),
):
    equipo = crear_equipo_service(db, datos)
    await realtime_hub.broadcast(
        "equipo.creado",
        {"equipo_id": equipo.id, "numero_inventario": equipo.numero_inventario, "estado": equipo.estado},
    )
    return equipo


@router.patch("/equipos/{equipo_id}", response_model=EquipoOut)
async def actualizar_equipo(
    datos: EquipoUpdate,
    equipo_id: int = Path(..., ge=1),
    _: Usuario = Depends(require_roles("laboratorista", "admin")),
    db: Session = Depends(get_db),
):
    equipo = actualizar_equipo_service(db, equipo_id, datos)
    await realtime_hub.broadcast(
        "equipo.actualizado",
        {"equipo_id": equipo.id, "numero_inventario": equipo.numero_inventario, "estado": equipo.estado},
    )
    return equipo


@router.delete("/equipos/{equipo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_equipo(
    equipo_id: int = Path(..., ge=1),
    _: Usuario = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    eliminar_equipo_service(db, equipo_id)
    await realtime_hub.broadcast("equipo.eliminado", {"equipo_id": equipo_id})
