# REPORTE DE PRÁCTICA DE LABORATORIO — UNIDAD 5 (PRÁCTICA 5.3)

**Institución:** Tecnológico Nacional de México / Instituto Tecnológico de Chiná  
**Carrera:** Ingeniería Informática · 7.º Semestre  
**Asignatura:** Programación en Ambiente Cliente–Servidor  
**Práctica:** 5.3 — Pruebas y construcción automática de artefactos (CI)  
**Fecha de elaboración:** 27 de noviembre de 2026  
**Integrante(s):** _[Tu nombre]_

---

## 1. Objetivo
Configurar una canalización CI en GitHub Actions que valide código con `pytest`, construya imágenes Docker etiquetadas por commit, compruebe integración real con `smoke.py` y entregue un artefacto verificable (`images.tar` + `SHA256SUMS`).

---

## 2. Estructura del repositorio

```text
prestamos-ci/
├── .github/workflows/ci.yml   ← pytest → build → smoke → tar → artifact
├── compose.yaml               ← IMAGE_TAG=${github.sha:-local}
├── dev.env / test.env
├── Dockerfile
├── inventory.py               ← catálogo 3 equipos
├── loans.py
├── requirements.txt / requirements-test.txt
├── smoke.py                   ← 6 comprobaciones HTTP reales
└── test_api.py                ← 8 pruebas con Stub
```

---

## 3. Pruebas automatizadas (`pytest`) — 8/8 aprobadas

![pytest 8/8 passed](evidencias/cap_u53_pytest_verde.png)

---

## 4. Regresión controlada — 6/8 fallidas (exit 1)

Se modificó `inventory.py` (`equipo_id in (1,3)` → `equipo_id == 2`) para simular un defecto. El build se bloqueó:

![pytest regresión 6 failed](evidencias/cap_u53_pytest_rojo.png)

Al restaurar `equipo_id in (1, 3)` la suite volvió a `8 passed`.

---

## 5. Prueba de humo sobre contenedores (`smoke.py`)

![smoke.py 6/6 aprobadas](evidencias/cap_u53_smoke_verde.png)

---

## 6. Empaquetado y verificación de integridad

```text
SHA-256 de images.tar:
99e9f4cd9e32095a80957461945755c9872ed530f9dd7bb6b0fdee908f789aad  images.tar
```

---

## 7. Matriz de evidencias (Regresión vs. Corrección)

| Evidencia | Regresión | Corrección |
|:---|:---|:---|
| Pruebas | `2/8` (exit 1) | `8/8` (exit 0) |
| Build / smoke | Omitido | `6/6` aprobadas |
| Artefacto generado | No | `solucion-<SHA>` |
| SHA-256 `images.tar` | N/A | `99e9f4cd...` |

> 📸 **[CAPTURA GITHUB ACTIONS]:** Pegar aquí la captura del job `verify-build` en rojo (regresión) y en verde (corrección) desde GitHub.com cuando subas el repositorio.

---

## 8. Preguntas de reflexión

1. **¿Por qué no construir si falla una prueba?** Evita generar artefactos defectuosos que podrían desplegarse por error.
2. **¿Qué distingue el SHA del commit del checksum del TAR?** El SHA identifica la versión del código; el checksum verifica la integridad del archivo empaquetado.
3. **¿Por qué el stub no detecta lo que sí detecta `smoke.py`?** El stub opera en memoria; `smoke.py` realiza peticiones HTTP reales entre contenedores separados.
