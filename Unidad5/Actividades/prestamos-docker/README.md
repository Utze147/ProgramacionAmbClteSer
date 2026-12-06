# Laboratorio de prestamos e inventario
Requisitos: Docker Desktop activo, Compose v2, puerto 8000 libre.

Desde la raiz del proyecto:

```powershell
docker compose up --build --wait --wait-timeout 120
```

Abrir http://localhost:8000/docs y probar `GET /prestamos/1/validar`.
Ver estado: `docker compose ps`. Logs: `docker compose logs --tail 30`.
Detener y eliminar contenedores/red: `docker compose down`.
Datos ficticios, sin autenticacion ni persistencia; solo uso local.
