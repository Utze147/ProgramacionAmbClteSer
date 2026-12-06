# Unidad 1 — Arquitectura, Diagramas C4, Matriz de Decisión y ADRs

## 1. Diagrama C4 — Nivel 1: Contexto del Sistema

```mermaid
flowchart TB
    EST["Estudiante (Navegador Web)"] -->|"Solicita préstamos y consulta catálogo (HTTPS/WSS)"| CL["ComparteLab v5"]
    LAB["Laboratorista (Web / CLI Monitor)"] -->|"Aprueba, entrega, registra devoluciones"| CL
    ADM["Administrador de Laboratorios"] -->|"Gestiona inventario, laboratorios y usuarios"| CL
```

## 2. Diagrama C4 — Nivel 2: Contenedores

```mermaid
flowchart LR
    WEB["SPA Web (HTML5/CSS/JS)"] -->|"HTTP + WS"| PROXY["Nginx Proxy Inverso (:80)"]
    CLI["CLI Monitor (Python httpx + websockets)"] -->|"HTTP + WS"| PROXY
    PROXY -->|"/api/v1/* & /ws/*"| API["FastAPI API + Realtime Hub (:8000)"]
    API -->|"SQLAlchemy"| DB[("PostgreSQL 16")]
    WORKER["Worker Asíncrono Outbox"] -->|"Polling idempotente"| DB
```

## 3. Matriz de Decisión de Protocolos

| Criterio | REST (HTTP/JSON) | WebSocket | SSE | gRPC | Outbox + Worker |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Dirección del flujo** | Petición-respuesta | Bidireccional | Unidireccional servidor→cliente | RPC tipado servicio-servicio | Asíncrono desacoplado |
| **Uso en ComparteLab** | CRUD, auth, reglas transaccionales | Sincronización de catálogo y préstamos en vivo | Flujo de notificaciones `/eventos/stream` | No requerido (no hay malla de microservicios) | Procesamiento confiable de eventos de dominio |
| **Latencia** | Baja/Media | Muy baja | Baja | Muy baja | Eventual (segundos) |
| **Costo operativo** | Mínimo | Bajo (gestión de reconexión) | Mínimo | Medio (Protobuf/HTTP2) | Bajo (tabla PostgreSQL) |

## 4. Registros de Decisión Arquitectónica (ADR)

- **ADR-001: Monolito Modular con Worker Desacoplado.** Se elige un monolito modular en FastAPI + un proceso worker ligero frente a microservicios distribuidos para evitar deuda operativa innecesaria manteniendo separación clara de capas (`routers`, `services`, `db`, `realtime`).
- **ADR-002: Patrón Outbox en Base de Datos Relacional.** Se registra cada evento de dominio en `eventos_outbox` dentro de la misma transacción del préstamo, garantizando consistencia atómica e idempotencia por `event_id`.
- **ADR-003: Autenticación JWT Stateless + RBAC en Servidor.** Se valida identidad y rol en cada petición y conexión WebSocket en el servidor, nunca delegando controles solo al cliente.
