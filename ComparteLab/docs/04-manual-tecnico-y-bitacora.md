# Unidad 5 — Manual Técnico, Pruebas de Humo y Bitácora de IA

## 1. Operación con Docker Compose

1. Levantar servicios: `docker compose up --build -d`
2. Verificar estado: `docker compose ps`
3. Ver logs estructurados: `docker compose logs -f api worker`
4. Detener servicios conservando datos: `docker compose down`

## 2. Pruebas de Humo (Smoke Tests)

1. `GET http://localhost:8080/health` debe responder `200 OK` con `"database": "connected"`.
2. `POST http://localhost:8080/api/v1/auth/login` con credenciales válidas debe retornar `access_token`.
3. Abrir `http://localhost:8080` en dos navegadores distintos (Estudiante y Laboratorista) y verificar que al solicitar un equipo, la actualización aparezca sin recargar.

## 3. Bitácora de Uso Responsable de Inteligencia Artificial

| Etapa | Objetivo | Verificación Realizada |
| :--- | :--- | :--- |
| Diseño | Unificación de los 5 proyectos del programa IFF-1019 en ComparteLab | Revisión manual contra `Programa_Programacion_ambiente_cliente_servidor_2026.pdf` |
| Backend & Seguridad | Implementación de JWT, RBAC, Outbox y WebSocket | Ejecución de suite `pytest` (7 pruebas de seguridad, integridad y tiempo real) y lint `ruff` |
| Frontend & Contenedores | SPA ComparteLab, Nginx proxy y `compose.yaml` | Validación de flujo completo de registro, login, préstamos y monitoreo |
