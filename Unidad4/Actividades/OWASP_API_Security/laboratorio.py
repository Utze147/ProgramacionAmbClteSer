from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict


def crear_api(corregida: bool):
    app = FastAPI(title=f"OWASP API Lab ({'Corregida' if corregida else 'Inicial'})")

    # Laboratorio en memoria, sin datos reales ni servicios externos.
    prestamos = {
        101: {
            "id": 101,
            "dueno": "ana",
            "equipo": "Laptop",
            "nota_interna": "Revision pendiente",
        },
        102: {
            "id": 102,
            "dueno": "luis",
            "equipo": "Proyector",
            "nota_interna": "Revision pendiente",
        },
    }

    # Identidades simuladas: NO son tokens de producción.
    usuarios = {
        "demo-ana": "ana",
        "demo-admin": "admin",
    }

    def identidad(token: str):
        usuario = usuarios.get(token)
        if usuario is None:
            raise HTTPException(401, "Identidad requerida")
        return usuario

    class Vista(BaseModel):
        id: int
        dueno: str
        equipo: str
        model_config = ConfigDict(extra="ignore")

    @app.get("/prestamos/{id}")
    def consultar(id: int, x_token: str = Header(default="")):
        usuario = identidad(x_token)
        objeto = prestamos.get(id)
        if objeto is None:
            raise HTTPException(404, "No existe")
        if corregida:
            if usuario not in (objeto["dueno"], "admin"):
                raise HTTPException(403, "Sin permiso")
            return Vista.model_validate(objeto)
        return objeto

    @app.get("/admin/prestamos")
    def listar_admin(x_token: str = Header(default="")):
        usuario = identidad(x_token)
        if corregida and usuario != "admin":
            raise HTTPException(403, "Rol no autorizado")
        if corregida:
            return [Vista.model_validate(p) for p in prestamos.values()]
        return list(prestamos.values())

    @app.get("/catalogo")
    def catalogo(limite: int = 2):
        if corregida and not 1 <= limite <= 20:
            raise HTTPException(422, "Limite entre 1 y 20")
        # Lista fija: nunca se reserva memoria según la entrada.
        return ["Laptop", "Proyector"][:limite]

    @app.get("/estado")
    def estado():
        if corregida:
            return {"estado": "ok"}
        return {
            "estado": "ok",
            "debug": True,
            "ruta_interna": "/demo/config",
        }

    return app


app = crear_api(True)