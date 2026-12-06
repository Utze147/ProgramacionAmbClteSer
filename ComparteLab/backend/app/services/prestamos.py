from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from ..core.errors import AppError
from ..db.models import Equipo, ObservacionResguardo, Prestamo, Usuario
from ..realtime.outbox import registrar_evento_outbox
from ..schemas.prestamos import (
    ObservacionCreate,
    PrestamoCreate,
    PrestamoDevolucion,
    PrestamoResolucion,
)

MAX_PRESTAMOS_ACTIVOS = 2


def _cargar_prestamo(db: Session, prestamo_id: int) -> Prestamo:
    prestamo = db.scalar(
        select(Prestamo)
        .options(
            joinedload(Prestamo.usuario),
            joinedload(Prestamo.equipo).joinedload(Equipo.laboratorio),
            selectinload(Prestamo.observaciones).joinedload(ObservacionResguardo.autor),
        )
        .where(Prestamo.id == prestamo_id)
    )
    if prestamo is None:
        raise AppError(
            404, "PRESTAMO_NO_ENCONTRADO", "El préstamo solicitado no existe."
        )
    return prestamo


def listar_prestamos_service(
    db: Session,
    current_user: Usuario,
    estado: str | None = None,
    usuario_id: int | None = None,
) -> list[Prestamo]:
    consulta = select(Prestamo).options(
        joinedload(Prestamo.usuario),
        joinedload(Prestamo.equipo).joinedload(Equipo.laboratorio),
        selectinload(Prestamo.observaciones).joinedload(ObservacionResguardo.autor),
    )

    if current_user.rol == "estudiante":
        consulta = consulta.where(Prestamo.usuario_id == current_user.id)
    elif usuario_id is not None:
        consulta = consulta.where(Prestamo.usuario_id == usuario_id)

    if estado:
        consulta = consulta.where(Prestamo.estado == estado)

    return list(
        db.scalars(consulta.order_by(Prestamo.fecha_solicitud.desc())).unique().all()
    )


def obtener_prestamo_service(
    db: Session, prestamo_id: int, current_user: Usuario
) -> Prestamo:
    prestamo = _cargar_prestamo(db, prestamo_id)
    if current_user.rol == "estudiante" and prestamo.usuario_id != current_user.id:
        raise AppError(
            403,
            "ACCESO_NO_AUTORIZADO",
            "No tienes permiso para consultar préstamos de otro usuario.",
        )
    return prestamo


def crear_prestamo_service(
    db: Session, datos: PrestamoCreate, current_user: Usuario
) -> tuple[Prestamo, str]:
    activos = db.scalar(
        select(func.count(Prestamo.id)).where(
            Prestamo.usuario_id == current_user.id,
            Prestamo.estado.in_(["pendiente", "aprobado"]),
        )
    )
    if activos is not None and activos >= MAX_PRESTAMOS_ACTIVOS:
        raise AppError(
            409,
            "LIMITE_PRESTAMOS",
            f"Has alcanzado el límite de {MAX_PRESTAMOS_ACTIVOS} préstamos o solicitudes activas.",
        )

    equipo = db.get(Equipo, datos.equipo_id)
    if equipo is None:
        raise AppError(404, "EQUIPO_NO_ENCONTRADO", "El equipo solicitado no existe.")

    if equipo.estado != "disponible":
        raise AppError(
            409,
            "EQUIPO_NO_DISPONIBLE",
            "El equipo ya está reservado, prestado o en mantenimiento.",
        )

    prestamo = Prestamo(
        usuario_id=current_user.id,
        equipo_id=equipo.id,
        motivo=datos.motivo.strip(),
        estado="pendiente",
        fecha_esperada_devolucion=datos.fecha_esperada_devolucion,
    )
    try:
        db.add(prestamo)
        equipo.estado = "pendiente"
        db.flush()
        evento = registrar_evento_outbox(
            db,
            "prestamo.solicitado",
            {
                "prestamo_id": prestamo.id,
                "equipo_id": equipo.id,
                "numero_inventario": equipo.numero_inventario,
                "usuario_id": current_user.id,
                "usuario_nombre": current_user.nombre,
                "estado_equipo": "pendiente",
            },
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return _cargar_prestamo(db, prestamo.id), evento.event_id


def aprobar_prestamo_service(
    db: Session, prestamo_id: int, datos: PrestamoResolucion, operador: Usuario
) -> tuple[Prestamo, str]:
    prestamo = _cargar_prestamo(db, prestamo_id)
    if prestamo.estado != "pendiente":
        raise AppError(
            409,
            "TRANSICION_INVALIDA",
            f"Solo se pueden aprobar solicitudes pendientes (estado actual: {prestamo.estado}).",
        )

    try:
        prestamo.estado = "aprobado"
        prestamo.aprobado_por_id = operador.id
        prestamo.equipo.estado = "prestado"
        if datos.comentario:
            db.add(
                ObservacionResguardo(
                    prestamo_id=prestamo.id,
                    autor_id=operador.id,
                    tipo="entrega",
                    estado_fisico=datos.estado_fisico,
                    comentario=datos.comentario.strip(),
                )
            )
        evento = registrar_evento_outbox(
            db,
            "prestamo.aprobado",
            {
                "prestamo_id": prestamo.id,
                "equipo_id": prestamo.equipo_id,
                "numero_inventario": prestamo.equipo.numero_inventario,
                "usuario_id": prestamo.usuario_id,
                "estado_equipo": "prestado",
            },
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return _cargar_prestamo(db, prestamo.id), evento.event_id


def rechazar_prestamo_service(
    db: Session, prestamo_id: int, datos: PrestamoResolucion, operador: Usuario
) -> tuple[Prestamo, str]:
    prestamo = _cargar_prestamo(db, prestamo_id)
    if prestamo.estado != "pendiente":
        raise AppError(
            409,
            "TRANSICION_INVALIDA",
            "Solo se pueden rechazar solicitudes en estado pendiente.",
        )

    try:
        prestamo.estado = "rechazado"
        prestamo.aprobado_por_id = operador.id
        prestamo.equipo.estado = "disponible"
        if datos.comentario:
            db.add(
                ObservacionResguardo(
                    prestamo_id=prestamo.id,
                    autor_id=operador.id,
                    tipo="incidencia",
                    estado_fisico=datos.estado_fisico,
                    comentario=datos.comentario.strip(),
                )
            )
        evento = registrar_evento_outbox(
            db,
            "prestamo.rechazado",
            {
                "prestamo_id": prestamo.id,
                "equipo_id": prestamo.equipo_id,
                "numero_inventario": prestamo.equipo.numero_inventario,
                "usuario_id": prestamo.usuario_id,
                "estado_equipo": "disponible",
            },
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return _cargar_prestamo(db, prestamo.id), evento.event_id


def cancelar_prestamo_service(
    db: Session, prestamo_id: int, current_user: Usuario
) -> tuple[Prestamo, str]:
    prestamo = _cargar_prestamo(db, prestamo_id)
    if current_user.rol == "estudiante" and prestamo.usuario_id != current_user.id:
        raise AppError(
            403,
            "ACCESO_NO_AUTORIZADO",
            "No puedes cancelar la solicitud de otro estudiante.",
        )
    if prestamo.estado != "pendiente":
        raise AppError(
            409,
            "TRANSICION_INVALIDA",
            "Solo se pueden cancelar solicitudes en estado pendiente.",
        )

    try:
        prestamo.estado = "cancelado"
        prestamo.equipo.estado = "disponible"
        evento = registrar_evento_outbox(
            db,
            "prestamo.cancelado",
            {
                "prestamo_id": prestamo.id,
                "equipo_id": prestamo.equipo_id,
                "numero_inventario": prestamo.equipo.numero_inventario,
                "usuario_id": prestamo.usuario_id,
                "estado_equipo": "disponible",
            },
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return _cargar_prestamo(db, prestamo.id), evento.event_id


def devolver_prestamo_service(
    db: Session, prestamo_id: int, datos: PrestamoDevolucion, operador: Usuario
) -> tuple[Prestamo, str]:
    prestamo = _cargar_prestamo(db, prestamo_id)
    if prestamo.estado == "devuelto":
        raise AppError(
            409,
            "PRESTAMO_YA_DEVUELTO",
            "Este préstamo ya fue registrado como devuelto.",
        )
    if prestamo.estado != "aprobado":
        raise AppError(
            409,
            "TRANSICION_INVALIDA",
            "Solo se pueden devolver préstamos aprobados activos.",
        )

    nuevo_estado_equipo = (
        "mantenimiento" if datos.estado_fisico == "danado" else "disponible"
    )
    try:
        prestamo.estado = "devuelto"
        prestamo.fecha_devolucion = datos.fecha_devolucion or date.today()
        prestamo.equipo.estado = nuevo_estado_equipo
        db.add(
            ObservacionResguardo(
                prestamo_id=prestamo.id,
                autor_id=operador.id,
                tipo="devolucion",
                estado_fisico=datos.estado_fisico,
                comentario=datos.comentario.strip(),
            )
        )
        evento = registrar_evento_outbox(
            db,
            "prestamo.devuelto",
            {
                "prestamo_id": prestamo.id,
                "equipo_id": prestamo.equipo_id,
                "numero_inventario": prestamo.equipo.numero_inventario,
                "usuario_id": prestamo.usuario_id,
                "estado_equipo": nuevo_estado_equipo,
                "estado_fisico": datos.estado_fisico,
            },
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return _cargar_prestamo(db, prestamo.id), evento.event_id


def agregar_observacion_service(
    db: Session, prestamo_id: int, datos: ObservacionCreate, operador: Usuario
) -> ObservacionResguardo:
    prestamo = _cargar_prestamo(db, prestamo_id)
    obs = ObservacionResguardo(
        prestamo_id=prestamo.id,
        autor_id=operador.id,
        tipo=datos.tipo,
        estado_fisico=datos.estado_fisico,
        comentario=datos.comentario.strip(),
    )
    db.add(obs)
    db.commit()
    db.refresh(obs)
    return obs
