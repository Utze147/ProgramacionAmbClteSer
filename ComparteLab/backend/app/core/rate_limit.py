import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import Request

from .errors import AppError


class SlidingWindowRateLimiter:
    """Limitador de tasa en memoria por clave (IP + ruta) para protección OWASP API4."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, max_requests: int, window_seconds: int = 60) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                raise AppError(
                    429,
                    "LIMITE_SOLICITUDES_EXCEDIDO",
                    "Demasiadas solicitudes en un periodo corto. Intenta nuevamente en un minuto.",
                )
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def client_ip_from_request(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
