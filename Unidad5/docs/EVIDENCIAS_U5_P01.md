# REPORTE DE PRÁCTICA DE LABORATORIO — UNIDAD 5 (PRÁCTICA 5.1)

**Institución:** Tecnológico Nacional de México / Instituto Tecnológico de Chiná  
**Carrera:** Ingeniería Informática · 7.º Semestre  
**Asignatura:** Programación en Ambiente Cliente–Servidor  
**Práctica:** 5.1 — Contenedores, despliegue e integración de la solución (Docker y Docker Compose)  
**Fecha de elaboración:** 27 de noviembre de 2026  
**Integrante(s):** _[Tu nombre]_

---

## 1. Objetivo de la práctica
Empaquetar dos servicios cliente–servidor (`inventory` y `loans`) en imágenes Docker reproducibles mediante un `Dockerfile` multi-etapa, definir dependencias de arranque con `healthcheck` en `compose.yaml` y verificar integración, tolerancia a fallos y recuperación con un solo comando documentado.

---

## 2. Entorno y herramientas verificadas

| Herramienta | Versión |
|:---|:---|
| Sistema operativo | Windows 11 (backend WSL 2) |
| Arquitectura | `x86_64` (contenedores Linux `amd64`) |
| Docker Engine | `29.9.3` |
| Docker Compose | `v5.7.1` |
| Imagen base fijada | `python:3.12.12-slim-bookworm@sha256:593bd06e...` |

---

## 3. Arquitectura del proyecto

```text
prestamos-docker/
├── .dockerignore
├── .env                 ← digest sha256 fijado
├── compose.yaml         ← healthcheck + depends_on
├── Dockerfile           ← multi-stage + appuser (UID 10001)
├── inventory.py         ← catálogo 3 equipos: 1✓ 2✗ 3✓
├── loans.py             ← consume inventory por HTTP interno
├── README.md
└── requirements.txt     ← 16 dependencias fijadas
```

---

## 4. Validación de configuración y arranque (E01, E02)

```powershell
docker compose config --quiet
docker compose up --build --wait --wait-timeout 120
docker compose ps
```

**Captura E02 — `docker compose ps` con ambos servicios `healthy`:**

![docker compose ps — ambos servicios healthy](evidencias/cap_u51_compose_ps.png)

---

## 5. Pruebas funcionales de integración (E03, E04)

### Equipo 1 — Disponible (`HTTP 200`, `disponible: true`)

![GET /prestamos/1/validar](evidencias/cap_u51_equipo1.png)

### Equipo 2 — No disponible (`HTTP 200`, `disponible: false`)

![GET /prestamos/2/validar](evidencias/cap_u51_equipo2.png)

### Equipo 3 — Disponible (`HTTP 200`, `disponible: true`) — Actividad integradora

![GET /prestamos/3/validar](evidencias/cap_u51_equipo3.png)

### Equipo 99 — Inexistente (`HTTP 404`)

![GET /prestamos/99/validar](evidencias/cap_u51_equipo99.png)

### Health check del servicio

![GET /health](evidencias/cap_u51_health.png)

---

## 6. Simulación de interrupción y recuperación (E05, E06)

![Detención de inventory (503) y recuperación (200)](evidencias/cap_u51_falla_recuperacion.png)

---

## 7. Reproducibilidad por digest (E08)

Imagen base fijada en `.env`:
```
PYTHON_BASE=python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c
```

---

## 8. Matriz resumen de evidencias (E01–E08)

| ID | Evidencia | Esperado | Real | Estado |
|:---|:---|:---|:---|:---|
| E01 | `docker compose config --quiet` | Sin errores | Exit 0 | ✅ |
| E02 | `docker compose ps` | 2 servicios `healthy` | `inventory` y `loans` Up (healthy) | ✅ |
| E03 | Equipos 1, 2 y 3 | 200 `true/false/true` | 200 (`true`, `false`, `true`) | ✅ |
| E04 | Equipo 99 | 404 | 404 `Equipo inexistente` | ✅ |
| E05 | Inventario detenido | 503 | 503 `Inventario no disponible` | ✅ |
| E06 | Recuperación | 200 | 200 `disponible: true` | ✅ |
| E07 | Clon limpio | Mismos casos aprobados | _(pendiente compañero)_ | ⏳ |
| E08 | Digest fijado | Registrado en `.env` | `sha256:593bd06e...` | ✅ |

---

## 9. Preguntas de reflexión

1. **¿Por qué `localhost` no permite consultar `inventory` desde `loans`?** Dentro de un contenedor `localhost` apunta a su propia interfaz loopback; para comunicación entre servicios se usa el nombre DNS del servicio (`http://inventory:8000`) resuelto por la red interna de Compose.
2. **¿Qué diferencia hay entre imagen, contenedor y servicio?** Imagen: plantilla inmutable. Contenedor: instancia ejecutable. Servicio: definición declarativa en `compose.yaml`.
3. **¿Por qué un `healthcheck` exitoso no garantiza la disponibilidad total?** Solo verifica que el proceso local responde; no valida sus dependencias externas (`inventory`).
4. **¿Qué garantiza un digest?** La descarga del mismo manifiesto inmutable; no garantiza reproducibilidad de la capa de aplicación si cambia la arquitectura.
5. **¿Cómo adaptarías la arquitectura con PostgreSQL?** Servicio `db` con volumen nombrado, `depends_on: service_healthy` y `pg_isready` como `healthcheck`.

---

## 10. Conclusión
Se empaquetaron y orquestaron ambos microservicios con un único comando reproducible, verificando aislamiento de red, ejecución sin `root` (`appuser`), manejo controlado de fallos (`503`) y recuperación automática al restablecer la dependencia.
