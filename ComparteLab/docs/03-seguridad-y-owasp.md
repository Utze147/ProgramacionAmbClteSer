# Unidad 4 — Seguridad, Modelo de Amenazas y Observabilidad

## 1. Modelo de Amenazas (OWASP API Security Top 10)

| Riesgo OWASP | Amenaza en ComparteLab | Mitigación Implementada |
| :--- | :--- | :--- |
| **API1: Broken Object Level Authorization** | Un estudiante consulta o cancela el préstamo de otro compañero. | Validación explícita `prestamo.usuario_id == current_user.id` en servidor (`403 ACCESO_NO_AUTORIZADO`). |
| **API2: Broken Authentication** | Fuerza bruta en login o tokens sin expiración. | Hash `bcrypt`, JWT con expiración (`exp`), y *rate limiting* por IP (`429`). |
| **API3: Broken Object Property Level Auth** | Un usuario se autoasigna rol `admin` al registrarse. | `RegisterRequest` no acepta campo `rol`; el servidor fija `rol="estudiante"`. |
| **API4: Unrestricted Resource Consumption** | Consultas masivas o abuso de endpoints. | Paginación acotada (`le=100`) y limitador de tasa deslizante. |
| **API8: Security Misconfiguration** | Secretos en código o errores internos expuestos. | Variables en `.env`, logs JSON con redacción de `password`/`token` y manejador uniforme `AppError`. |

## 2. Matriz de Roles y Permisos (RBAC)

| Operación | `estudiante` | `laboratorista` | `admin` |
| :--- | :---: | :---: | :---: |
| Consultar catálogo y laboratorios | Sí | Sí | Sí |
| Solicitar préstamo / cancelar propio | Sí | Sí | Sí |
| Consultar préstamos ajenos | No (403) | Sí | Sí |
| Aprobar / rechazar / devolver préstamo | No (403) | Sí | Sí |
| Crear / editar equipos | No (403) | Sí | Sí |
| Eliminar equipos / gestionar usuarios y labs | No (403) | No (403) | Sí |

## 3. Observabilidad y Trazabilidad

- Cada petición HTTP genera o propaga el encabezado `X-Correlation-ID`.
- Los logs se emiten en formato JSON estructurado con `timestamp`, `level`, `correlation_id`, `method`, `path`, `status_code` y `duration_ms`.
- Endpoints operativos: `GET /health`, `GET /ready`, `GET /metrics`.
