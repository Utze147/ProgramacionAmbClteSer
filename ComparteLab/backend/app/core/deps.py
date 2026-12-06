from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..db.database import get_db
from ..db.models import Usuario
from .errors import AppError
from .security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    """Obtiene y valida el usuario autenticado a partir del Bearer JWT."""
    if credentials is None or not credentials.credentials:
        raise AppError(
            401,
            "NO_AUTENTICADO",
            "Se requiere iniciar sesión para acceder a este recurso.",
        )

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AppError(401, "TOKEN_INVALIDO", "Identificador de sesión inválido.") from exc

    usuario = db.get(Usuario, user_id)
    if usuario is None:
        raise AppError(401, "USUARIO_NO_EXISTE", "La cuenta asociada al token no existe.")
    if not usuario.activo:
        raise AppError(403, "USUARIO_INACTIVO", "Tu cuenta se encuentra desactivada.")
    return usuario


def require_roles(*roles: str):
    """Genera una dependencia que exige uno de los roles permitidos."""

    def _checker(usuario: Usuario = Depends(get_current_user)) -> Usuario:
        if usuario.rol not in roles:
            raise AppError(
                403,
                "PERMISO_DENEGADO",
                "No cuentas con permisos suficientes para realizar esta operación.",
            )
        return usuario

    return _checker
