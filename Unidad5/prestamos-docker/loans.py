import os
import httpx
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Prestamos")
URL = os.getenv("INVENTORY_URL", "http://inventory:8000")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/prestamos/{equipo_id}/validar")
async def validate(equipo_id: int):
    try:
        async with httpx.AsyncClient(timeout=2) as client:
            res = await client.get(f"{URL}/equipos/{equipo_id}")
    except httpx.RequestError:
        raise HTTPException(503, "Inventario no disponible")
    if res.status_code == 404:
        raise HTTPException(404, "Equipo inexistente")
    if res.status_code != 200:
        raise HTTPException(503, "Inventario no disponible")
    return {"equipo_id": equipo_id, "disponible": res.json()["disponible"]}
