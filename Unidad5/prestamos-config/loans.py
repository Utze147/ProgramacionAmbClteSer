import os
import math
import httpx
from fastapi import FastAPI, HTTPException

# Configuración leída una vez al iniciar el proceso (fail fast).
ENV = os.environ["APP_ENV"]
URL = os.environ["INVENTORY_URL"].rstrip("/")
TIMEOUT = float(os.environ["REQUEST_TIMEOUT"])

if ENV not in {"development", "test"}:
    raise ValueError("APP_ENV invalido")
if not URL.startswith(("http://", "https://")):
    raise ValueError("INVENTORY_URL invalida")
if not math.isfinite(TIMEOUT) or not 0 < TIMEOUT <= 10:
    raise ValueError("REQUEST_TIMEOUT invalido")

app = FastAPI(title="Prestamos")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/info")
def info():
    return {"environment": ENV, "timeout": TIMEOUT}


@app.get("/prestamos/{equipo_id}/validar")
async def validate(equipo_id: int):
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            res = await client.get(f"{URL}/equipos/{equipo_id}")
    except httpx.RequestError:
        raise HTTPException(503, "Inventario no disponible")
    if res.status_code == 404:
        raise HTTPException(404, "Equipo inexistente")
    if res.status_code != 200:
        raise HTTPException(503, "Inventario no disponible")
    return {"equipo_id": equipo_id, "disponible": res.json()["disponible"]}
