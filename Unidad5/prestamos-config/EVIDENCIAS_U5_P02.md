# REPORTE DE PRÁCTICA DE LABORATORIO — UNIDAD 5 (PRÁCTICA 5.2)

**Institución:** Tecnológico Nacional de México / Instituto Tecnológico de Chiná  
**Carrera:** Ingeniería Informática · 7.º Semestre  
**Asignatura:** Programación en Ambiente Cliente–Servidor  
**Práctica:** 5.2 — Configuración externa y cambio de ambiente  
**Fecha de elaboración:** 27 de noviembre de 2026  
**Integrante(s):** _[Tu nombre / Nombre de tu compañero]_  

---

## 1. Objetivo de la práctica
Separar la configuración de ambiente del código fuente y de las imágenes Docker (principio *Twelve-Factor*), leyendo variables al iniciar el proceso (`fail fast`) y demostrando el cambio entre los ambientes **desarrollo**, **prueba** y **alternativo (reto)** sin reconstruir imágenes, verificando la identidad exacta mediante el `sha256` de cada imagen.

---

## 2. Estructura del proyecto

```text
prestamos-config/
├── .dockerignore           # Excluye config/, .env*, .git/, .venv/, __pycache__/
├── .gitignore              # Excluye .env*, config/*.local.env, .venv/, *.log
├── compose.yaml            # Variables obligatorias (:?) e interpolación de HOST_PORT
├── Dockerfile              # Multi-stage (itchina/inventory:2.0 e itchina/loans:2.0)
├── inventory.py            # Servicio de inventario (equipos 1 y 2)
├── loans.py                # Servicio de préstamos con validación fail-fast al arranque
├── README.md               # Comandos de construcción, cambio y retorno
├── requirements.txt        # Dependencias fijadas
└── config/
    ├── dev.env             # APP_ENV=development, REQUEST_TIMEOUT=3, HOST_PORT=8000
    ├── test.env            # APP_ENV=test, REQUEST_TIMEOUT=1, HOST_PORT=8002
    ├── alt.env             # Reto: APP_ENV=test, REQUEST_TIMEOUT=2, HOST_PORT=8003
    └── invalid.local.env   # Prueba negativa local: REQUEST_TIMEOUT=0
```

---

## 3. Evidencias de ejecución

### 3.1 Construcción única y despliegue en Desarrollo (`config/dev.env`)
Se construyeron las imágenes **una sola vez** y se levantó el ambiente de desarrollo en el puerto `8000`:

```powershell
docker compose --env-file config/dev.env build
docker compose --env-file config/dev.env up -d --no-build --pull never --wait
```

**Resultados observados:**
* `GET http://localhost:8000/info` → `{"environment":"development","timeout":3.0}`
* `GET http://localhost:8000/prestamos/1/validar` → `{"equipo_id":1,"disponible":true}` `[HTTP 200]`
* `GET http://localhost:8000/prestamos/2/validar` → `{"equipo_id":2,"disponible":false}` `[HTTP 200]`
* `GET http://localhost:8000/prestamos/99/validar` → `{"detail":"Equipo inexistente"}` `[HTTP 404]`

**IDs reales registrados en Desarrollo:**
* **Image ID `loans` (`itchina/loans:2.0`):** `sha256:84a0faecae0c8f5f1bcb85fc7d7da5c451ec28c8a65e3a3e56d8f0eb99015681`
* **Image ID `inventory` (`itchina/inventory:2.0`):** `sha256:962f789a093fc902aa2d55c0b1452af1233b44fb6f0d88c206c8e2880a497ddf`
* **Container ID `loans` (dev):** `0141a497b3dd0eb06826aa3ebb63d0fb233e4a7b75cff47c46f833ef5fe89914`

---

### 3.2 Cambio a Prueba (`config/test.env`) y Reto (`config/alt.env`) sin reconstruir
Se recrearon los contenedores sin ejecutar `build` (`--no-build --pull never --force-recreate`):

```powershell
docker compose --env-file config/test.env up -d --no-build --pull never --force-recreate --wait
```

**Resultados en Prueba (puerto `8002`, timeout `1 s`):**
* `GET http://localhost:8002/info` → `{"environment":"test","timeout":1.0}`
* `GET http://localhost:8002/prestamos/1/validar` → `{"equipo_id":1,"disponible":true}` `[HTTP 200]`
* `GET http://localhost:8002/prestamos/2/validar` → `{"equipo_id":2,"disponible":false}` `[HTTP 200]`
* `GET http://localhost:8002/prestamos/99/validar` → `{"detail":"Equipo inexistente"}` `[HTTP 404]`
* **Verificación de identidad:**
  * Misma imagen `loans`: `True` (`sha256:84a0faec...`)
  * Misma imagen `inventory`: `True` (`sha256:962f789a...`)
  * Contenedor distinto al de `dev`: `True`

**Resultados del Reto Alternativo (`config/alt.env`, puerto `8003`, timeout `2 s`):**
* `GET http://localhost:8003/info` → `{"environment":"test","timeout":2.0}`
* `GET http://localhost:8003/prestamos/1/validar` → `{"equipo_id":1,"disponible":true}` `[HTTP 200]`
* Misma imagen `loans`: `True`

---

### 3.3 Tabla comparativa de ambientes

| Caso | Desarrollo (`dev.env`) | Prueba (`test.env`) | Reto (`alt.env`) |
| :--- | :--- | :--- | :--- |
| `GET /info` | `200` · `development` / `3.0` | `200` · `test` / `1.0` | `200` · `test` / `2.0` |
| Equipo 1 | `200` · `true` | `200` · `true` | `200` · `true` |
| Equipo 2 | `200` · `false` | `200` · `false` | `200` · `false` |
| Equipo 99 | `404` | `404` | `404` |
| Image ID `loans` | `sha256:84a0faec...` | `sha256:84a0faec...` (Idéntica) | `sha256:84a0faec...` (Idéntica) |
| Image ID `inventory` | `sha256:962f789a...` | `sha256:962f789a...` (Idéntica) | `sha256:962f789a...` (Idéntica) |

---

### 3.4 Prueba negativa (`REQUEST_TIMEOUT=0`) y recuperación
Se creó `config/invalid.local.env` con `REQUEST_TIMEOUT=0`. Al intentar levantar Compose sin reconstruir:

```text
container prestamos-lab-loans-1 exited (1)
...
  File "/app/loans.py", line 16, in <module>
    raise ValueError("REQUEST_TIMEOUT invalido")
ValueError: REQUEST_TIMEOUT invalido
```

Posteriormente se recuperó el ambiente de desarrollo sin reconstruir (`config/dev.env`), obteniendo nuevamente `{"environment":"development","timeout":3.0}` con la misma imagen `sha256:84a0faec...`.

---

## 4. Preguntas de cierre

1. **¿Qué diferencia hay entre imagen y contenedor?**  
   La imagen es una plantilla inmutable de solo lectura (código + dependencias); el contenedor es una instancia en ejecución que recibe su configuración externa (`environment`, `ports`) al crearse.
2. **¿Por qué `--env-file` no inyecta por sí solo todas las variables?**  
   `--env-file` solo pone las variables disponibles para la **interpolación** dentro de `compose.yaml`. Para que entren al proceso Python dentro del contenedor, deben declararse explícitamente en la sección `environment:` del servicio.
3. **¿Qué diferencia existe entre reiniciar y recrear?**  
   `docker compose restart` reinicia el contenedor existente conservando sus variables de entorno anteriores; `up --force-recreate` destruye el contenedor y crea uno nuevo con los valores actualizados del archivo `.env`, manteniendo intacta la imagen.
4. **¿Cómo evitarías que prueba accediera a datos de producción?**  
   Usando redes aisladas, nombres de proyecto Compose distintos, archivos de entorno y secretos separados por ambiente, y credenciales con permisos mínimos que nunca apunten a la base de datos de producción.

---

## 5. Conclusión
No fue necesario construir otra imagen al cambiar entre desarrollo (`8000`), prueba (`8002`) y el ambiente alternativo (`8003`), porque la lógica de negocio es idéntica y toda la configuración variable se externalizó mediante variables de entorno validadas al arranque.
