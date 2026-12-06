import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .core.config import get_settings
from .core.errors import AppError
from .core.logging import correlation_id_var, logger
from .db.database import Base, SessionLocal, engine
from .db.seed import seed_initial_data
from .routers import auth, catalogo, eventos, health, prestamos
from .routers.health import metrics_registry


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    logger.info("ComparteLab API iniciada correctamente")
    yield


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API REST y Tiempo Real para gestión integral de préstamos y resguardos de laboratorio.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Correlation-ID"],
    expose_headers=["X-Correlation-ID"],
)


@app.middleware("http")
async def observability_and_security_middleware(request: Request, call_next):
    corr_id = request.headers.get("X-Correlation-ID") or str(uuid4())
    token_ctx = correlation_id_var.set(corr_id)
    start = time.perf_counter()
    metrics_registry.total_requests += 1

    try:
        response = await call_next(request)
    except Exception:
        metrics_registry.total_errors_5xx += 1
        logger.exception("Error interno no controlado")
        correlation_id_var.reset(token_ctx)
        return JSONResponse(
            status_code=500,
            headers={"X-Correlation-ID": corr_id},
            content={
                "error": {
                    "codigo": "ERROR_INTERNO",
                    "mensaje": "Ocurrió un error interno inesperado.",
                    "correlation_id": corr_id,
                }
            },
        )

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    if 400 <= response.status_code < 500:
        metrics_registry.total_errors_4xx += 1
    elif response.status_code >= 500:
        metrics_registry.total_errors_5xx += 1

    response.headers["X-Correlation-ID"] = corr_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

    logger.info(
        "HTTP request",
        extra={
            "extra_data": {
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            }
        },
    )
    correlation_id_var.reset(token_ctx)
    return response


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    corr_id = correlation_id_var.get("-")
    contenido = {
        "error": {
            "codigo": exc.codigo,
            "mensaje": exc.mensaje,
            "correlation_id": corr_id,
        }
    }
    if exc.detalles is not None:
        contenido["error"]["detalles"] = exc.detalles
    return JSONResponse(
        status_code=exc.status_code,
        headers={"X-Correlation-ID": corr_id},
        content=contenido,
    )


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    corr_id = correlation_id_var.get("-")
    return JSONResponse(
        status_code=422,
        headers={"X-Correlation-ID": corr_id},
        content={
            "error": {
                "codigo": "DATOS_INVALIDOS",
                "mensaje": "La solicitud contiene datos inválidos.",
                "correlation_id": corr_id,
                "detalles": exc.errors(),
            }
        },
    )


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(catalogo.router)
app.include_router(prestamos.router)
app.include_router(eventos.router)
