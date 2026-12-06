import signal
import sys
import time

from ..core.config import get_settings
from ..core.logging import logger
from ..db.database import Base, SessionLocal, engine
from .outbox import procesar_lote_outbox

_running = True


def _handle_stop(signum, frame):
    global _running
    _running = False
    logger.info("Worker Outbox recibiendo señal de apagado", extra={"extra_data": {"signal": signum}})


def run_worker() -> None:
    """Ciclo principal del worker asíncrono para procesamiento de eventos outbox."""
    settings = get_settings()
    Base.metadata.create_all(bind=engine)

    signal.signal(signal.SIGINT, _handle_stop)
    signal.signal(signal.SIGTERM, _handle_stop)

    logger.info(
        "Worker Outbox de ComparteLab iniciado",
        extra={"extra_data": {"poll_interval": settings.worker_poll_interval_seconds}},
    )

    while _running:
        db = SessionLocal()
        try:
            procesados = procesar_lote_outbox(
                db, max_retries=settings.worker_max_retries
            )
            if procesados > 0:
                logger.info(
                    "Lote outbox completado",
                    extra={"extra_data": {"procesados": procesados}},
                )
        except Exception as exc:
            logger.error(
                "Excepción en ciclo del worker",
                extra={"extra_data": {"error": str(exc)}},
            )
        finally:
            db.close()

        time.sleep(settings.worker_poll_interval_seconds)


if __name__ == "__main__":
    run_worker()
    sys.exit(0)
