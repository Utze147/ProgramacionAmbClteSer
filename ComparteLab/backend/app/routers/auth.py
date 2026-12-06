from fastapi import APIRouter, Depends, Path, Request, status
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.deps import get_current_user, require_roles
from ..core.rate_limit import client_ip_from_request, rate_limiter
from ..db.database import get_db
from ..db.models import Usuario
from ..schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UsuarioAdminCreate,
    UsuarioAdminUpdate,
    UsuarioOut,
)
from ..services.auth import (
    authenticate_user,
    create_user_by_admin,
    list_users,
    register_student,
    update_user_by_admin,
)

router = APIRouter(tags=["Autenticación y Usuarios"])


@router.post("/api/v1/auth/login", response_model=TokenResponse)
def login(
    datos: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rate_limiter.check(
        f"login:{client_ip_from_request(request)}",
        max_requests=settings.rate_limit_auth_per_minute,
    )
    return authenticate_user(db, datos)


@router.post(
    "/api/v1/auth/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    datos: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rate_limiter.check(
        f"register:{client_ip_from_request(request)}",
        max_requests=settings.rate_limit_auth_per_minute,
    )
    return register_student(db, datos)


@router.get("/api/v1/auth/me", response_model=UsuarioOut)
def me(current_user: Usuario = Depends(get_current_user)):
    return current_user


@router.get("/api/v1/usuarios", response_model=list[UsuarioOut])
def listar_usuarios(
    _: Usuario = Depends(require_roles("admin", "laboratorista")),
    db: Session = Depends(get_db),
):
    return list_users(db)


@router.post(
    "/api/v1/usuarios",
    response_model=UsuarioOut,
    status_code=status.HTTP_201_CREATED,
)
def crear_usuario(
    datos: UsuarioAdminCreate,
    _: Usuario = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return create_user_by_admin(db, datos)


@router.patch("/api/v1/usuarios/{user_id}", response_model=UsuarioOut)
def actualizar_usuario(
    datos: UsuarioAdminUpdate,
    user_id: int = Path(..., ge=1),
    _: Usuario = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return update_user_by_admin(db, user_id, datos)
