# REPORTE DE PRÁCTICA DE LABORATORIO — UNIDAD 5 (PRÁCTICA 5.5)

**Institución:** Tecnológico Nacional de México / Instituto Tecnológico de Chiná  
**Carrera:** Ingeniería Informática · 7.º Semestre  
**Asignatura:** Programación en Ambiente Cliente–Servidor  
**Práctica:** 5.5 — Métricas, incidentes, retrospectiva y defensa técnica  
**Fecha de elaboración:** 27–28 de noviembre de 2026  
**Servidor:** ThinkCentre · Debian Linux  
**Integrante(s):** _[Tu nombre]_

---

## 1. Objetivo
Recopilar métricas cuantitativas de disponibilidad y latencia en tres fases, elaborar una bitácora formal, realizar una retrospectiva con acciones de mejora verificables y preparar la presentación de defensa técnica.

---

## 2. Métricas por fase (`medir.py` — 20 solicitudes × 0.2 s)

![Resumen de métricas 3 fases](evidencias/cap_u55_metricas_resumen.png)

---

## 3. Tabla resumen de métricas

| Fase | Solicitudes | Correctas | Éxito % | Fallo % | Promedio (ms) | p95 (ms) |
|:---|:---|:---|:---|:---|:---|:---|
| **Antes** | 20 | 20 | 100.0 | 0.0 | 19.32 | 25.36 |
| **Durante** | 20 | 0 | 0.0 | 100.0 | 74.10 | 80.81 |
| **Después** | 20 | 20 | 100.0 | 0.0 | 19.92 | 26.45 |

> 📊 **[GRÁFICA EXCEL 1]:** Barras agrupadas — % éxito (verde) y % fallo (rojo) por fase: `100 / 0 / 100` vs `0 / 100 / 0`.
> 
> 📊 **[GRÁFICA EXCEL 2]:** Columnas — p95 (ms) por fase: `25.36 → 80.81 → 26.45`.
>
> *(Importar `antes.csv`, `durante.csv` y `despues.csv` de la carpeta `evidencia_vm/`)*

---

## 4. Recursos del sistema post-recuperación

```
CONTAINER                   CPU %    MEM USAGE / LIMIT       MEM %
u5-equipo01-loans-1         0.17%    41.75 MiB / 7.148 GiB   0.57%
u5-equipo01-inventory-1    12.34%    32.22 MiB / 7.148 GiB   0.44%
```

---

## 5. Bitácora formal del incidente

| Campo | Detalle |
|:---|:---|
| **ID** | INC-U5-001 |
| **Inicio (UTC)** | 2026-11-28T00:54:40Z |
| **Fin (UTC)** | 2026-11-28T00:54:56Z |
| **Duración** | 16 s |
| **Tiempo de recuperación** | 12 s |
| **Impacto** | 100% de solicitudes de negocio → HTTP 503 |
| **Causa raíz** | Contenedor `inventory` detenido (`dc stop inventory`) |
| **Efecto en `loans`** | Siguió `healthy` pero rechazó peticiones de negocio (`503`) |
| **Acción de recuperación** | `dc up -d --no-build --pull never --wait --wait-timeout 120` |
| **Criterio de aceptación** | ≤ 120 s → **CUMPLIDO** (12 s) |

---

## 6. Retrospectiva: hallazgos y acciones de mejora

| # | Hallazgo | Acción | Responsable | Fecha objetivo |
|:---|:---|:---|:---|:---|
| 1 | `healthcheck` de `loans` reporta `healthy` aunque `inventory` esté caído | Implementar `/ready` en `loans` que llame a `inventory/health` | Dev | Sprint+1 |
| 2 | Recuperación manual requiere intervención | Agregar `restart: unless-stopped` + cron de vigilancia cada 30 s | Ops | Sprint+1 |
| 3 | Sin alerta automática al inicio del incidente | Webhook/email al detectar 3 errores 503 consecutivos en `medir.py` | Dev | Sprint+2 |

---

## 7. Esquema de defensa técnica (8 diapositivas)

| Diapositiva | Contenido |
|:---|:---|
| **1** | Portada — nombre, práctica, institución, fecha |
| **2** | Arquitectura — `loans → inventory`, redes Docker, puertos |
| **3** | Pipeline CI — `pytest → build → smoke → tar → artifact` |
| **4** | Despliegue — `SCP / sha256sum / docker image load / dc up --no-build` |
| **5** | Métricas — tabla y gráficas p95 y % éxito (3 fases) |
| **6** | Incidente y recuperación — bitácora INC-U5-001, 12 s |
| **7** | Retrospectiva — 3 hallazgos, 3 acciones, responsables |
| **8** | Conclusión — distinción `health` (liveness) vs `readiness` |

---

## 8. Reflexión técnica final
La práctica demostró que un `healthcheck` que solo verifica la vida del proceso local no garantiza la disponibilidad real. Durante la falla, `loans` aparecía `healthy` en Compose pero retornaba `HTTP 503` al 100% de solicitudes de negocio.

La distinción entre **liveness** (`/health` — el proceso respira) y **readiness** (`/ready` — puede atender peticiones) es fundamental en arquitecturas de microservicios. En producción, solo el `readiness` debe usarse como criterio de enrutamiento de tráfico y de alerta de incidentes.
