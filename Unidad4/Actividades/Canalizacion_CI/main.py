




from datetime import datetime, timedelta, timezone
from typing import Optional

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from pydantic import BaseModel

app = FastAPI(title="U4.2 - Préstamos (Argon2 + JWT + RBAC + BOLA)")

SECRET_KEY = "clave-secreta-practica-u42-campus"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

ph = PasswordHasher()
security = HTTPBearer(auto_error=False)


def hash_password(plain: str) -> str:
    return ph.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return ph.verify(hashed, plain)
    except VerifyMismatchError:
        return False


USERS_DB = {
    "ana": {
        "username": "ana",
        "password_hash": hash_password("AnaPass123!"),
        "rol": "alumno",
    },
    "luis": {
        "username": "luis",
        "password_hash": hash_password("LuisPass123!"),
        "rol": "alumno",
    },
    "sup1": {
        "username": "sup1",
        "password_hash": hash_password("SupPass123!"),
        "rol": "supervisor",
    },
    "admin1": {
        "username": "admin1",
        "password_hash": hash_password("AdminPass123!"),
        "rol": "admin",
    },
}

PRESTAMOS_DB = {
    101: {
        "id": 101,
        "equipo": "Multímetro Fluke",
        "owner": "ana",
        "estado": "activo",
        "aprobado_por": None,
    },
    102: {
        "id": 102,
        "equipo": "Osciloscopio Tektronix",
        "owner": "luis",
        "estado": "activo",
        "aprobado_por": None,
    },
    103: {
        "id": 103,
        "equipo": "Analizador Lógico",
        "owner": "ana",
        "estado": "pendiente",
        "aprobado_por": None,
    },
}

NEXT_ID = 104


class LoginRequest(BaseModel):
    username: str
    password: str


class PrestamoCreate(BaseModel):
    equipo: str


def create_access_token(username: str, rol: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": username,
        "rol": rol,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)).timestamp()),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> dict:
    if creds is None or creds.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token faltante o inválido",
        )
    try:
        payload = jwt.decode(creds.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        rol = payload.get("rol")
        if not username or not rol or username not in USERS_DB:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales de token no válidas",
            )
        return {"username": username, "rol": rol}
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado",
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token malformado o firma inválida",
        )


def require_roles(*allowed_roles: str):
    def _checker(user: dict = Depends(get_current_user)) -> dict:
        if user["rol"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Rol '{user['rol']}' sin permisos para esta operación",
            )
        return user

    return _checker


def can_access_prestamo(prestamo: dict, user: dict) -> bool:
    if user["rol"] in ("supervisor", "admin"):
        return True
    return prestamo["owner"] == user["username"]


@app.post("/login")
def login(data: LoginRequest):
    user = USERS_DB.get(data.username)
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
        )
    token = create_access_token(user["username"], user["rol"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "username": user["username"],
        "rol": user["rol"],
    }


@app.get("/prestamos")
def listar_prestamos(user: dict = Depends(get_current_user)):
    if user["rol"] in ("supervisor", "admin"):
        return list(PRESTAMOS_DB.values())
    return [p for p in PRESTAMOS_DB.values() if p["owner"] == user["username"]]


@app.post("/prestamos", status_code=status.HTTP_201_CREATED)
def crear_prestamo(
    body: PrestamoCreate,
    user: dict = Depends(require_roles("alumno", "supervisor", "admin")),
):
    global NEXT_ID
    nuevo = {
        "id": NEXT_ID,
        "equipo": body.equipo,
        "owner": user["username"],
        "estado": "pendiente" if user["rol"] == "alumno" else "activo",
        "aprobado_por": None if user["rol"] == "alumno" else user["username"],
    }
    PRESTAMOS_DB[NEXT_ID] = nuevo
    NEXT_ID += 1
    return nuevo


@app.get("/prestamos/{prestamo_id}")
def obtener_prestamo(prestamo_id: int, user: dict = Depends(get_current_user)):
    prestamo = PRESTAMOS_DB.get(prestamo_id)
    if not prestamo:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")
    if not can_access_prestamo(prestamo, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado (BOLA): el préstamo pertenece a otro usuario",
        )
    return prestamo


@app.post("/prestamos/{prestamo_id}/aprobar")
def aprobar_prestamo(
    prestamo_id: int,
    user: dict = Depends(require_roles("supervisor", "admin")),
):
    prestamo = PRESTAMOS_DB.get(prestamo_id)
    if not prestamo:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")
    prestamo["estado"] = "aprobado"
    prestamo["aprobado_por"] = user["username"]
    return prestamo


@app.delete("/prestamos/{prestamo_id}")
def eliminar_prestamo(
    prestamo_id: int,
    user: dict = Depends(require_roles("admin")),
):
    if prestamo_id not in PRESTAMOS_DB:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")
    eliminado = PRESTAMOS_DB.pop(prestamo_id)
    return {"eliminado": eliminado["id"], "estado": "eliminado"}


#Codigo para hacer Error 500
# from datetime import datetime, timedelta, timezone
# from typing import Optional

# from argon2 import PasswordHasher
# from argon2.exceptions import VerifyMismatchError
# from fastapi import Depends, FastAPI, HTTPException, status
# from fastapi.responses import JSONResponse
# from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
# import jwt
# from pydantic import BaseModel

# app = FastAPI(title="U4.2 - Préstamos (Argon2 + JWT + RBAC + BOLA)")

# SECRET_KEY = "clave-secreta-practica-u42-campus"
# ALGORITHM = "HS256"
# ACCESS_TOKEN_EXPIRE_MINUTES = 60

# ph = PasswordHasher()
# security = HTTPBearer(auto_error=False)


# def hash_password(plain: str) -> str:
#     return ph.hash(plain)


# def verify_password(plain: str, hashed: str) -> bool:
#     try:
#         return ph.verify(hashed, plain)
#     except VerifyMismatchError:
#         return False


# USERS_DB = {
#     "ana": {
#         "username": "ana",
#         "password_hash": hash_password("AnaPass123!"),
#         "rol": "alumno",
#     },
#     "luis": {
#         "username": "luis",
#         "password_hash": hash_password("LuisPass123!"),
#         "rol": "alumno",
#     },
#     "sup1": {
#         "username": "sup1",
#         "password_hash": hash_password("SupPass123!"),
#         "rol": "supervisor",
#     },
#     "admin1": {
#         "username": "admin1",
#         "password_hash": hash_password("AdminPass123!"),
#         "rol": "admin",
#     },
# }

# PRESTAMOS_DB = {
#     101: {
#         "id": 101,
#         "equipo": "Multímetro Fluke",
#         "owner": "ana",
#         "estado": "activo",
#         "aprobado_por": None,
#     },
#     102: {
#         "id": 102,
#         "equipo": "Osciloscopio Tektronix",
#         "owner": "luis",
#         "estado": "activo",
#         "aprobado_por": None,
#     },
#     103: {
#         "id": 103,
#         "equipo": "Analizador Lógico",
#         "owner": "ana",
#         "estado": "pendiente",
#         "aprobado_por": None,
#     },
# }

# NEXT_ID = 104


# class LoginRequest(BaseModel):
#     username: str
#     password: str


# class PrestamoCreate(BaseModel):
#     equipo: str


# def create_access_token(username: str, rol: str) -> str:
#     now = datetime.now(timezone.utc)
#     payload = {
#         "sub": username,
#         "rol": rol,
#         "iat": int(now.timestamp()),
#         "exp": int((now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)).timestamp()),
#     }
#     return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


# def get_current_user(
#     creds: Optional[HTTPAuthorizationCredentials] = Depends(security),
# ) -> dict:
#     if creds is None or creds.scheme.lower() != "bearer":
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Token faltante o inválido",
#         )
#     try:
#         payload = jwt.decode(creds.credentials, SECRET_KEY, algorithms=[ALGORITHM])
#         username = payload.get("sub")
#         rol = payload.get("rol")
#         if not username or not rol or username not in USERS_DB:
#             raise HTTPException(
#                 status_code=status.HTTP_401_UNAUTHORIZED,
#                 detail="Credenciales de token no válidas",
#             )
#         return {"username": username, "rol": rol}
#     except jwt.ExpiredSignatureError:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Token expirado",
#         )
#     except jwt.PyJWTError:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Token malformado o firma inválida",
#         )


# def require_roles(*allowed_roles: str):
#     def _checker(user: dict = Depends(get_current_user)) -> dict:
#         if user["rol"] not in allowed_roles:
#             raise HTTPException(
#                 status_code=status.HTTP_403_FORBIDDEN,
#                 detail=f"Rol '{user['rol']}' sin permisos para esta operación",
#             )
#         return user

#     return _checker


# def can_access_prestamo(prestamo: dict, user: dict) -> bool:
#     if user["rol"] in ("supervisor", "admin"):
#         return True
#     return prestamo["owner"] == user["username"]


# @app.post("/login")
# def login(data: LoginRequest):
#     user = USERS_DB.get(data.username)
#     if not user or not verify_password(data.password, user["password_hash"]):
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Usuario o contraseña incorrectos",
#         )
#     token = create_access_token(user["username"], user["rol"])
#     return {
#         "access_token": token,
#         "token_type": "bearer",
#         "username": user["username"],
#         "rol": user["rol"],
#     }


# @app.get("/prestamos")
# def listar_prestamos(user: dict = Depends(get_current_user)):
#     if user["rol"] in ("supervisor", "admin"):
#         return list(PRESTAMOS_DB.values())
#     return [p for p in PRESTAMOS_DB.values() if p["owner"] == user["username"]]


# @app.post("/prestamos", status_code=status.HTTP_201_CREATED)
# def crear_prestamo(
#     body: PrestamoCreate,
#     user: dict = Depends(require_roles("alumno", "supervisor", "admin")),
# ):
#     global NEXT_ID
#     nuevo = {
#         "id": NEXT_ID,
#         "equipo": body.equipo,
#         "owner": user["username"],
#         "estado": "pendiente" if user["rol"] == "alumno" else "activo",
#         "aprobado_por": None if user["rol"] == "alumno" else user["username"],
#     }
#     PRESTAMOS_DB[NEXT_ID] = nuevo
#     NEXT_ID += 1
#     return nuevo


# @app.get("/prestamos/{prestamo_id}")
# def obtener_prestamo(prestamo_id: int, user: dict = Depends(get_current_user)):
#     prestamo = PRESTAMOS_DB.get(prestamo_id)
#     if not prestamo:
#         raise HTTPException(status_code=404, detail="Préstamo no encontrado")
#     if not can_access_prestamo(prestamo, user):
#         # SIMULACIÓN DE REGRESIÓN (403 -> 500)
#         return JSONResponse(
#             status_code=500,
#             content={"detail": "Error interno por regresión simulada"},
#         )
#     return prestamo


# @app.post("/prestamos/{prestamo_id}/aprobar")
# def aprobar_prestamo(
#     prestamo_id: int,
#     user: dict = Depends(require_roles("supervisor", "admin")),
# ):
#     prestamo = PRESTAMOS_DB.get(prestamo_id)
#     if not prestamo:
#         raise HTTPException(status_code=404, detail="Préstamo no encontrado")
#     prestamo["estado"] = "aprobado"
#     prestamo["aprobado_por"] = user["username"]
#     return prestamo


# @app.delete("/prestamos/{prestamo_id}")
# def eliminar_prestamo(
#     prestamo_id: int,
#     user: dict = Depends(require_roles("admin")),
# ):
#     if prestamo_id not in PRESTAMOS_DB:
#         raise HTTPException(status_code=404, detail="Préstamo no encontrado")
#     eliminado = PRESTAMOS_DB.pop(prestamo_id)
#     return {"eliminado": eliminado["id"], "estado": "eliminado"}