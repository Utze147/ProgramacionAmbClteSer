# Unidad 3 — Protocolo de Eventos y Comunicación en Tiempo Real

## 1. Diagrama de Secuencia (Dos Clientes Simultáneos)

```mermaid
sequenceDiagram
    participant E as Estudiante (Web)
    participant API as FastAPI + Hub
    participant DB as PostgreSQL (Outbox)
    participant L as Laboratorista (Web / CLI)
    participant W as Worker Outbox

    L->>API: WS /ws/inventario?token=JWT_LAB
    API-->>L: {"tipo": "conexion.establecida"}
    E->>API: POST /api/v1/prestamos (equipo_id=3)
    API->>DB: Transacción: INSERT prestamo + UPDATE equipo + INSERT outbox
    API-->>L: WS Broadcast {"tipo": "prestamo.solicitado", "datos": {...}}
    API-->>E: 201 Created
    W->>DB: Consulta pendientes en eventos_outbox
    W->>DB: Marca evento como procesado (idempotente por event_id)
```

## 2. Esquema de Mensajes

Todos los mensajes emitidos por WebSocket (`/ws/inventario`) y SSE (`/api/v1/eventos/stream`) siguen el contrato:

```json
{
  "event_id": "uuid-v4",
  "tipo": "prestamo.solicitado | prestamo.aprobado | prestamo.rechazado | prestamo.cancelado | prestamo.devuelto | equipo.creado | equipo.actualizado",
  "timestamp": "2026-12-02T20:00:00+00:00",
  "datos": {
    "prestamo_id": 12,
    "equipo_id": 3,
    "estado_equipo": "pendiente"
  }
}
```

## 3. Confiabilidad y Manejo de Fallas

- **Heartbeat y Reconexión:** El cliente web envía `ping` cada 25s y aplica *exponential backoff* (`1.5s` hasta `15s`) ante desconexiones.
- **Idempotencia:** `eventos_outbox.event_id` posee restricción `UNIQUE`. El worker verifica `estado == "procesado"` antes de ejecutar, evitando efectos duplicados ante reintentos.
