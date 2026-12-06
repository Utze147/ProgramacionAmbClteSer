from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..core.errors import AppError
from ..core.security import create_access_token, hash_password, verify_password
from ..db.models import Usuario
from ..schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UsuarioAdminCreate,
    UsuarioAdminUpdate,
    UsuarioOut,
)


def authenticate_user(db: Session, datos: LoginRequest) -> TokenResponse:
    ident = datos.identificador.strip()
    usuario = db.scalar(
        select(Usuario).where(
            or_(
                Usuario.correo == ident.lower(),
                Usuario.matricula == ident.upper(),
            )
        )
    )
    if usuario is None or not verify_password(datos.password, usuario.password_hash):
        raise AppError(
            401,
            "CREDENCIALES_INVALIDAS",
            "Correo/matrícula o contraseña incorrectos.",
        )
    if not usuario.activo:
        raise AppError(
            403,
            "USUARIO_INACTIVO",
            "La cuenta se encuentra suspendida. Contacta al administrador.",
        )

    token, expires_at = create_access_token(str(usuario.id), usuario.rol)
    return TokenResponse(
        access_token=token,
        expires_at=expires_at,
        usuario=UsuarioOut.model_validate(usuario),
    )


def register_student(db: Session, datos: RegisterRequest) -> TokenResponse:
    correo_norm = datos.correo.strip().lower()
    existente = db.scalar(
        select(Usuario).where(
            or_(
                Usuario.correo == correo_norm,
                Usuario.matricula == datos.matricula,
            )
        )
    )
    if existente is not None:
        raise AppError(
            409,
            "USUARIO_DUPLICADO",
            "Ya existe una cuenta registrada con esa matrícula o correo.",
        )

    usuario = Usuario(
        matricula=datos.matricula,
        nombre=datos.nombre.strip(),
        correo=correo_norm,
        password_hash=hash_password(datos.password),
        rol="estudiante",
        activo=True,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)

    token, expires_at = create_access_token(str(usuario.id), usuario.rol)
    return TokenResponse(
        access_token=token,
        expires_at=expires_at,
        usuario=UsuarioOut.model_validate(usuario),
    )


def list_users(db: Session) -> list[Usuario]:
    return list(db.scalars(select(Usuario).order_by(Usuario.id.asc())).all())


def create_user_by_admin(db: Session, datos: UsuarioAdminCreate) -> Usuario:
    correo_norm = datos.correo.strip().lower()
    existente = db.scalar(
        select(Usuario).where(
            or_(
                Usuario.correo == correo_norm,
                Usuario.matricula == datos.matricula,
            )
        )
    )
    if existente is not None:
        raise AppError(
            409,
            "USUARIO_DUPLICADO",
            "Ya existe una cuenta con esa matrícula o correo.",
        )

    usuario = Usuario(
        matricula=datos.matricula,
        nombre=datos.nombre.strip(),
        correo=correo_norm,
        password_hash=hash_password(datos.password),
        rol=datos.rol,
        activo=True,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


def update_user_by_admin(
    db: Session, user_id: int, datos: UsuarioAdminUpdate
) -> Usuario:
    usuario = db.get(Usuario, user_id)
    if usuario is None:
        raise AppError(404, "USUARIO_NO_ENCONTRADO", "El usuario solicitado no existe.")

    if datos.nombre is not None:
        usuario.nombre = datos.nombre.strip()
    if datos.rol is not None:
        usuario.rol = datos.rol
    if datos.activo is not None:
        usuario.activo = datos.activo

    db.commit()
    db.refresh(usuario)
    return usuario
