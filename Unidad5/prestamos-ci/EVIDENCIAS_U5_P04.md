# REPORTE DE PRÁCTICA DE LABORATORIO — UNIDAD 5 (PRÁCTICA 5.4)

**Institución:** Tecnológico Nacional de México / Instituto Tecnológico de Chiná  
**Carrera:** Ingeniería Informática · 7.º Semestre  
**Asignatura:** Programación en Ambiente Cliente–Servidor  
**Práctica:** 5.4 — Despliegue, pruebas de humo y recuperación ante fallos  
**Fecha de elaboración:** 27–28 de noviembre de 2026  
**Servidor:** ThinkCentre · Debian Linux · x86_64 · Python 3.13.5 · Docker 29.9.3  
**Integrante(s):** _[Tu nombre]_

---

## 1. Objetivo
Desplegar el artefacto de la Práctica 5.3 en un servidor Linux real (sin reconstruir imágenes), ejecutar pruebas de humo en modo **normal** y **degradado**, simular la interrupción de un servicio, medir el tiempo de recuperación y decidir si el sistema cumple el criterio de aceptación (≤ 120 s).

---

## 2. Verificación de requisitos en Debian

```
x86_64 | Docker 29.9.3 | Compose v5.7.0 | Python 3.13.5
Disco disponible: 19 G (33% usado)  SSH: OpenSSH activo
```

---

## 3. Transferencia del artefacto e integridad

![SCP + SHA256 + docker image load](evidencias/cap_u54_deploy_ssh.png)

**Checksum verificado:** `images.tar: La suma coincide`

---

## 4. Fase A — Línea base (5/5 aprobadas)

![smoke.py modo normal 5/5](evidencias/cap_u54_smoke_A_normal.png)

---

## 5. Fase B — Falla controlada

![smoke.py falla: 2/5 normal, 3/3 degradado](evidencias/cap_u54_smoke_B_falla.png)

---

## 6. Fase C — Recuperación (5/5 aprobadas)

![smoke.py recuperación 5/5 — 12 segundos](evidencias/cap_u54_smoke_C_recuperacion.png)

**✅ Criterio de aceptación cumplido: recuperación en 12 s (límite: 120 s)**

---

## 7. Tabla resumen de fases

| Fase | Humo normal | Humo degradado | Solicitudes OK | Latencia media | p95 |
|:---|:---|:---|:---|:---|:---|
| A — Línea base | 5/5 ✅ | — | 20/20 (100%) | 19.32 ms | 25.36 ms |
| B — Falla activa | 2/5 ⚠️ | 3/3 ✅ | 0/20 (0%) | 74.10 ms | 80.81 ms |
| C — Recuperada | 5/5 ✅ | — | 20/20 (100%) | 19.92 ms | 26.45 ms |
| **Recuperación** | — | — | — | **12 s** | ≤ 120 s ✅ |

---

## 8. Bitácora del incidente

| Campo | Valor |
|:---|:---|
| **ID** | INC-U5-001 |
| **Inicio (UTC)** | 2026-11-28T00:54:40Z |
| **Duración** | 16 s |
| **Recuperación** | 12 s |
| **Impacto** | 100% de `/prestamos/*/validar` → HTTP 503 |
| **Causa raíz** | `dc stop inventory` (simulación de caída de dependencia) |
| **Acción** | `dc up -d --no-build --pull never --wait` |
| **Decisión** | ✅ ACEPTADO — 12 s << 120 s |

---

## 9. Preguntas de reflexión

1. **¿Por qué `degraded` aprueba cuando `normal` falla?** Porque verifica que `loans` detecta y reporta correctamente la caída de su dependencia (`503`), confirmando que el manejo de fallos funciona.
2. **¿Cuándo elegirías recuperación vs. rollback?** Recuperación para fallos de dependencia externa temporal; rollback para código o configuración defectuosa desplegada.
3. **¿Cómo mejorarías la estrategia?** Con `restart: unless-stopped`, un `readinessProbe` que verifique conectividad real con `inventory` y una alerta automática al primer fallo del `healthcheck`.
