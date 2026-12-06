from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .auth import UsuarioOut
from .catalogo import EquipoOut


class ObservacionCreate(BaseModel):
    tipo: Literal["entrega", "devolucion", "incidencia"] = "incidencia"
    estado_fisico: Literal["optimo", "desgaste", "danado"] = "optimo"
    comentario: str = Field(min_length=3, max_length=400)


class ObservacionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    prestamo_id: int
    autor_id: int
    tipo: str
    estado_fisico: str
    comentario: str
    creado_en: datetime
    autor: UsuarioOut | None = None


class PrestamoCreate(BaseModel):
    equipo_id: int = Field(gt=0)
    motivo: str = Field(min_length=5, max_length=300)
    fecha_esperada_devolucion: date

    @field_validator("fecha_esperada_devolucion")
    @classmethod
    def validar_fecha(cls, valor: date) -> date:
        if valor < date.today():
            raise ValueError("La fecha esperada de devolución no puede ser pasada.")
        return valor


class PrestamoResolucion(BaseModel):
    comentario: str | None = Field(default=None, max_length=400)
    estado_fisico: Literal["optimo", "desgaste", "danado"] = "optimo"


class PrestamoDevolucion(BaseModel):
    fecha_devolucion: date | None = None
    estado_fisico: Literal["optimo", "desgaste", "danado"] = "optimo"
    comentario: str = Field(
        default="Equipo devuelto y verificado en laboratorio.",
        min_length=3,
        max_length=400,
    )


class PrestamoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_id: int
    equipo_id: int
    aprobado_por_id: int | None
    motivo: str
    estado: str
    fecha_solicitud: datetime
    fecha_esperada_devolucion: date
    fecha_devolucion: date | None
    usuario: UsuarioOut | None = None
    equipo: EquipoOut | None = None
    observaciones: list[ObservacionOut] = []
