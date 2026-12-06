# ComparteLab — Sistema Integral de Préstamos y Resguardos de Laboratorio

**ComparteLab** es una plataforma distribuida cliente-servidor para la gestión de catálogos de equipos de laboratorio, solicitudes de préstamo, validación de resguardos físicos, sincronización en tiempo real entre múltiples usuarios y operación contenerizada.

---

## Mapa de Unidades Implementadas

| Unidad | Proyecto / Alcance | Evidencia en este repositorio |
| :--- | :--- | :--- |
| **Unidad 1** | Arquitectura, C4, Matriz de Decisión, ADRs | [`docs/01-arquitectura-c4-y-adr.md`](docs/01-arquitectura-c4-y-adr.md) |
| **Unidad 2** | API REST `/api/v1` (5 recursos), OpenAPI, colección HTTP | `backend/app/routers/`, [`docs/openapi.json`](docs/openapi.json), [`docs/requests.http`](docs/requests.http) |
| **Unidad 3** | WebSocket `/ws/inventario`, SSE, Outbox + Worker idempotente | `backend/app/realtime/`, [`docs/02-protocolo-eventos.md`](docs/02-protocolo-eventos.md) |
| **Unidad 4** | JWT, RBAC, autorización por objeto, OWASP, logs JSON, `/health`, `pytest` | `backend/app/core/`, `backend/tests/`, [`docs/03-seguridad-y-owasp.md`](docs/03-seguridad-y-owasp.md) |
| **Unidad 5** | Docker Compose, Nginx proxy, `cli_monitor`, CI/CD y manual técnico | `compose.yaml`, `cli_monitor/`, `.github/workflows/ci.yml`, [`docs/04-manual-tecnico-y-bitacora.md`](docs/04-manual-tecnico-y-bitacora.md) |

---

## Puesta en Marcha Reproducible

### Opción 1: Docker Compose (Recomendada — Stack Completo)

```bash
cp .env.example .env
docker compose up --build -d
```

- **Aplicación Web (Nginx + SPA):** `http://localhost:8080`
- **API & Swagger OpenAPI:** `http://localhost:8080/docs` (o directo `http://127.0.0.1:8000/docs`)
- **Salud del sistema:** `http://localhost:8080/health`

### Opción 2: Ejecución Local (Sin Docker)

1. **Backend API:**
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```
2. **Worker Outbox (en otra terminal):**
   ```bash
   cd backend
   python -m app.realtime.worker
   ```
3. **Frontend Web (en otra terminal):**
   ```bash
   cd frontend
   python -m http.server 5500
   ```
   Abrir `http://localhost:5500` en el navegador.

4. **Segundo Consumidor Interoperable (`cli_monitor`):**
   ```bash
   python cli_monitor/monitor.py --url http://127.0.0.1:8000 --usuario LAB001 --password LabStaff2026!
   ```

---

## Cuentas Iniciales Sembradas (Seed Idempotente)

| Rol | Matrícula | Correo | Contraseña |
| :--- | :--- | :--- | :--- |
| `admin` | `ADMIN001` | `admin@compartelab.edu.mx` | `AdminLab2026!` |
| `laboratorista` | `LAB001` | `laboratorista@compartelab.edu.mx` | `LabStaff2026!` |
| `estudiante` | `20230101` | `carlos.mendoza@compartelab.edu.mx` | `Estudiante2026!` |
| `estudiante` | `20230102` | `ana.torres@compartelab.edu.mx` | `Estudiante2026!` |

*(Cualquier estudiante nuevo puede registrarse directamente desde la pestaña **Crear cuenta** en la pantalla de acceso).*

---

## Pruebas Automatizadas y Calidad

```bash
cd backend
ruff check app tests
python -m pytest -v
```
