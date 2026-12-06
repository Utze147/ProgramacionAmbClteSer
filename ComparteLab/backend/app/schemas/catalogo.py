from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LaboratorioCreate(BaseModel):
    codigo: str = Field(min_length=2, max_length=20)
    nombre: str = Field(min_length=3, max_length=120)
    ubicacion: str = Field(min_length=3, max_length=150)
    responsable: str = Field(min_length=3, max_length=120)


class LaboratorioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    nombre: str
    ubicacion: str
    responsable: str


class EquipoCreate(BaseModel):
    laboratorio_id: int = Field(gt=0)
    tipo: Literal["laptop", "proyector", "osciloscopio", "kit_iot", "camara", "otro"]
    marca: str = Field(min_length=2, max_length=60)
    modelo: str = Field(min_length=1, max_length=80)
    numero_inventario: str = Field(min_length=3, max_length=50)
    descripcion: str | None = Field(default=None, max_length=500)


class EquipoUpdate(BaseModel):
    laboratorio_id: int | None = Field(default=None, gt=0)
    tipo: (
        Literal["laptop", "proyector", "osciloscopio", "kit_iot", "camara", "otro"]
        | None
    ) = None
    marca: str | None = Field(default=None, min_length=2, max_length=60)
    modelo: str | None = Field(default=None, min_length=1, max_length=80)
    estado: Literal["disponible", "pendiente", "prestado", "mantenimiento"] | None = None
    descripcion: str | None = Field(default=None, max_length=500)


class EquipoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    laboratorio_id: int
    tipo: str
    marca: str
    modelo: str
    numero_inventario: str
    estado: str
    descripcion: str | None = None
    laboratorio: LaboratorioOut | None = None


class PaginatedEquiposOut[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int
