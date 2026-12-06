from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class LoginRequest(BaseModel):
    identificador: str = Field(
        min_length=3,
        max_length=150,
        description="Correo institucional o matrícula",
    )
    password: str = Field(min_length=6, max_length=128)


class RegisterRequest(BaseModel):
    matricula: str = Field(min_length=3, max_length=20)
    nombre: str = Field(min_length=3, max_length=120)
    correo: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("matricula")
    @classmethod
    def normalizar_matricula(cls, valor: str) -> str:
        limpio = valor.strip().upper()
        if not limpio.replace("-", "").isalnum():
            raise ValueError("La matrícula debe ser alfanumérica.")
        return limpio


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    matricula: str
    nombre: str
    correo: str
    rol: str
    activo: bool
    creado_en: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    usuario: UsuarioOut


class UsuarioAdminCreate(BaseModel):
    matricula: str = Field(min_length=3, max_length=20)
    nombre: str = Field(min_length=3, max_length=120)
    correo: EmailStr
    password: str = Field(min_length=8, max_length=128)
    rol: Literal["estudiante", "laboratorista", "admin"] = "laboratorista"

    @field_validator("matricula")
    @classmethod
    def normalizar_matricula(cls, valor: str) -> str:
        return valor.strip().upper()


class UsuarioAdminUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=3, max_length=120)
    rol: Literal["estudiante", "laboratorista", "admin"] | None = None
    activo: bool | None = None
