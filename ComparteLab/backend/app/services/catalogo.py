from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from ..core.errors import AppError
from ..db.models import Equipo, Laboratorio, Prestamo
from ..schemas.catalogo import EquipoCreate, EquipoUpdate, LaboratorioCreate


def listar_laboratorios_service(db: Session) -> list[Laboratorio]:
    return list(db.scalars(select(Laboratorio).order_by(Laboratorio.id.asc())).all())


def crear_laboratorio_service(db: Session, datos: LaboratorioCreate) -> Laboratorio:
    codigo = datos.codigo.strip().upper()
    existente = db.scalar(select(Laboratorio).where(Laboratorio.codigo == codigo))
    if existente is not None:
        raise AppError(
            409,
            "LABORATORIO_DUPLICADO",
            "Ya existe un laboratorio registrado con ese código.",
        )
    lab = Laboratorio(
        codigo=codigo,
        nombre=datos.nombre.strip(),
        ubicacion=datos.ubicacion.strip(),
        responsable=datos.responsable.strip(),
    )
    db.add(lab)
    db.commit()
    db.refresh(lab)
    return lab


def listar_equipos_service(
    db: Session,
    estado: str | None = None,
    tipo: str | None = None,
    laboratorio_id: int | None = None,
    buscar: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Equipo], int]:
    consulta = select(Equipo).options(joinedload(Equipo.laboratorio))
    count_consulta = select(func.count(Equipo.id))

    filtros = []
    if estado:
        filtros.append(Equipo.estado == estado)
    if tipo:
        filtros.append(Equipo.tipo == tipo)
    if laboratorio_id is not None:
        filtros.append(Equipo.laboratorio_id == laboratorio_id)
    if buscar:
        patron = f"%{buscar.strip()}%"
        filtros.append(
            or_(
                Equipo.marca.ilike(patron),
                Equipo.modelo.ilike(patron),
                Equipo.numero_inventario.ilike(patron),
                Equipo.tipo.ilike(patron),
            )
        )

    for f in filtros:
        consulta = consulta.where(f)
        count_consulta = count_consulta.where(f)

    total = db.scalar(count_consulta) or 0
    items = list(
        db.scalars(
            consulta.order_by(Equipo.id.asc()).limit(limit).offset(offset)
        ).all()
    )
    return items, int(total)


def obtener_equipo_service(db: Session, equipo_id: int) -> Equipo:
    equipo = db.scalar(
        select(Equipo)
        .options(joinedload(Equipo.laboratorio))
        .where(Equipo.id == equipo_id)
    )
    if equipo is None:
        raise AppError(404, "EQUIPO_NO_ENCONTRADO", "El equipo solicitado no existe.")
    return equipo


def crear_equipo_service(db: Session, datos: EquipoCreate) -> Equipo:
    lab = db.get(Laboratorio, datos.laboratorio_id)
    if lab is None:
        raise AppError(
            404, "LABORATORIO_NO_ENCONTRADO", "El laboratorio indicado no existe."
        )

    inv = datos.numero_inventario.strip().upper()
    duplicado = db.scalar(select(Equipo).where(Equipo.numero_inventario == inv))
    if duplicado is not None:
        raise AppError(
            409,
            "INVENTARIO_DUPLICADO",
            "Ya existe un equipo con ese número de inventario.",
        )

    equipo = Equipo(
        laboratorio_id=datos.laboratorio_id,
        tipo=datos.tipo,
        marca=datos.marca.strip(),
        modelo=datos.modelo.strip(),
        numero_inventario=inv,
        estado="disponible",
        descripcion=datos.descripcion.strip() if datos.descripcion else None,
    )
    db.add(equipo)
    db.commit()
    return obtener_equipo_service(db, equipo.id)


def actualizar_equipo_service(
    db: Session, equipo_id: int, datos: EquipoUpdate
) -> Equipo:
    equipo = obtener_equipo_service(db, equipo_id)
    if datos.laboratorio_id is not None:
        if db.get(Laboratorio, datos.laboratorio_id) is None:
            raise AppError(
                404, "LABORATORIO_NO_ENCONTRADO", "El laboratorio indicado no existe."
            )
        equipo.laboratorio_id = datos.laboratorio_id
    if datos.tipo is not None:
        equipo.tipo = datos.tipo
    if datos.marca is not None:
        equipo.marca = datos.marca.strip()
    if datos.modelo is not None:
        equipo.modelo = datos.modelo.strip()
    if datos.estado is not None:
        equipo.estado = datos.estado
    if datos.descripcion is not None:
        equipo.descripcion = datos.descripcion.strip()

    db.commit()
    return obtener_equipo_service(db, equipo.id)


def eliminar_equipo_service(db: Session, equipo_id: int) -> None:
    equipo = obtener_equipo_service(db, equipo_id)
    activo = db.scalar(
        select(Prestamo.id).where(
            Prestamo.equipo_id == equipo_id,
            Prestamo.estado.in_(["pendiente", "aprobado"]),
        )
    )
    if activo is not None:
        raise AppError(
            409,
            "EQUIPO_CON_PRESTAMO_ACTIVO",
            "No se puede eliminar un equipo con solicitudes o préstamos activos.",
        )
    db.delete(equipo)
    db.commit()
