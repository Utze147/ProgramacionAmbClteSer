from datetime import datetime, timezone
import json
import time
from typing import Optional
import uuid

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

METRICS: dict = {
    "requests_total": 0,
    "errors_total": 0,
    "errors_by_type": {
        "inventory_connection_error": 0,
        "storage_unavailable": 0,
        "other_error": 0,
    },
    "latencies_ms": [],
    "last_correlation_ids": [],
}


def reset_metrics() -> None:
    METRICS["requests_total"] = 0
    METRICS["errors_total"] = 0
    METRICS["errors_by_type"] = {
        "inventory_connection_error": 0,
        "storage_unavailable": 0,
        "other_error": 0,
    }
    METRICS["latencies_ms"] = []
    METRICS["last_correlation_ids"] = []


def get_or_create_correlation_id(header_val: Optional[str]) -> str:
    if header_val and header_val.strip():
        return header_val.strip()
    return str(uuid.uuid4())


def log_event(
    level: str,
    service: str,
    event: str,
    correlation_id: str,
    **extra,
) -> None:
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "service": service,
        "event": event,
        "correlation_id": correlation_id,
        **extra,
    }
    print(json.dumps(record, ensure_ascii=False), flush=True)


def record_error(error_type: str, correlation_id: str, detail: str = "") -> None:
    METRICS["errors_total"] += 1
    if error_type in METRICS["errors_by_type"]:
        METRICS["errors_by_type"][error_type] += 1
    else:
        METRICS["errors_by_type"]["other_error"] += 1

    log_event(
        level="ERROR",
        service="loans",
        event=error_type,
        correlation_id=correlation_id,
        error_type=error_type,
        detail=detail,
    )


def get_metrics_snapshot() -> dict:
    lats = METRICS["latencies_ms"]
    avg_ms = round(sum(lats) / len(lats), 2) if lats else 0.0
    return {
        "requests_total": METRICS["requests_total"],
        "errors_total": METRICS["errors_total"],
        "errors_by_type": dict(METRICS["errors_by_type"]),
        "avg_latency_ms": avg_ms,
        "recent_correlation_ids": list(METRICS["last_correlation_ids"][-10:]),
    }


class CorrelationMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, service_name: str = "loans"):
        super().__init__(app)
        self.service_name = service_name

    async def dispatch(self, request: Request, call_next):
        corr_id = get_or_create_correlation_id(request.headers.get("X-Correlation-ID"))
        request.state.correlation_id = corr_id
        start = time.perf_counter()

        METRICS["requests_total"] += 1
        METRICS["last_correlation_ids"].append(corr_id)

        log_event(
            level="INFO",
            service=self.service_name,
            event="request_start",
            correlation_id=corr_id,
            method=request.method,
            path=request.url.path,
        )

        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        METRICS["latencies_ms"].append(elapsed_ms)

        response.headers["X-Correlation-ID"] = corr_id
        log_event(
            level="INFO",
            service=self.service_name,
            event="request_end",
            correlation_id=corr_id,
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            latency_ms=elapsed_ms,
        )
        return response