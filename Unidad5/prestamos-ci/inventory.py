from fastapi import FastAPI, HTTPException

app = FastAPI(title="Inventario")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/equipos/{equipo_id}")
def equipment(equipo_id: int):
    # Catálogo ampliado con equipo 3 disponible (Actividad integradora)
    if equipo_id not in (1, 2, 3):
        raise HTTPException(404, "Equipo inexistente")
    return {"id": equipo_id, "disponible": equipo_id in (1, 3)}
