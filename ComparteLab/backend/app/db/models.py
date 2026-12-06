from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    matricula: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(120))
    correo: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(20), default="estudiante", index=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    prestamos: Mapped[list[Prestamo]] = relationship(
        back_populates="usuario",
        foreign_keys="Prestamo.usuario_id",
    )
    prestamos_aprobados: Mapped[list[Prestamo]] = relationship(
        back_populates="aprobado_por",
        foreign_keys="Prestamo.aprobado_por_id",
    )
    observaciones: Mapped[list[ObservacionResguardo]] = relationship(
        back_populates="autor"
    )


class Laboratorio(Base):
    __tablename__ = "laboratorios"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(120))
    ubicacion: Mapped[str] = mapped_column(String(150))
    responsable: Mapped[str] = mapped_column(String(120))

    equipos: Mapped[list[Equipo]] = relationship(back_populates="laboratorio")


class Equipo(Base):
    __tablename__ = "equipos"

    id: Mapped[int] = mapped_column(primary_key=True)
    laboratorio_id: Mapped[int] = mapped_column(ForeignKey("laboratorios.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(40), index=True)
    marca: Mapped[str] = mapped_column(String(60))
    modelo: Mapped[str] = mapped_column(String(80))
    numero_inventario: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    estado: Mapped[str] = mapped_column(String(20), default="disponible", index=True)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)

    laboratorio: Mapped[Laboratorio] = relationship(back_populates="equipos")
    prestamos: Mapped[list[Prestamo]] = relationship(back_populates="equipo")


class Prestamo(Base):
    __tablename__ = "prestamos"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    equipo_id: Mapped[int] = mapped_column(ForeignKey("equipos.id"), index=True)
    aprobado_por_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id"), nullable=True
    )
    motivo: Mapped[str] = mapped_column(String(300))
    estado: Mapped[str] = mapped_column(String(20), default="pendiente", index=True)
    fecha_solicitud: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )
    fecha_esperada_devolucion: Mapped[date] = mapped_column(Date)
    fecha_devolucion: Mapped[date | None] = mapped_column(Date, nullable=True)

    usuario: Mapped[Usuario] = relationship(
        back_populates="prestamos",
        foreign_keys=[usuario_id],
    )
    aprobado_por: Mapped[Usuario | None] = relationship(
        back_populates="prestamos_aprobados",
        foreign_keys=[aprobado_por_id],
    )
    equipo: Mapped[Equipo] = relationship(back_populates="prestamos")
    observaciones: Mapped[list[ObservacionResguardo]] = relationship(
        back_populates="prestamo",
        cascade="all, delete-orphan",
    )


class ObservacionResguardo(Base):
    __tablename__ = "observaciones_resguardo"

    id: Mapped[int] = mapped_column(primary_key=True)
    prestamo_id: Mapped[int] = mapped_column(ForeignKey("prestamos.id"), index=True)
    autor_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    tipo: Mapped[str] = mapped_column(String(20))
    estado_fisico: Mapped[str] = mapped_column(String(20), default="optimo")
    comentario: Mapped[str] = mapped_column(String(400))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    prestamo: Mapped[Prestamo] = relationship(back_populates="observaciones")
    autor: Mapped[Usuario] = relationship(back_populates="observaciones")


class EventoOutbox(Base):
    __tablename__ = "eventos_outbox"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    tipo_evento: Mapped[str] = mapped_column(String(60), index=True)
    payload_json: Mapped[str] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(String(20), default="pendiente", index=True)
    intentos: Mapped[int] = mapped_column(Integer, default=0)
    ultimo_error: Mapped[str | None] = mapped_column(String(250), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    procesado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
