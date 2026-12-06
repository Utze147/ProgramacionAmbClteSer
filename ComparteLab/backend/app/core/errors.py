from typing import Any


class AppError(Exception):
    """Excepción de dominio controlada para respuestas de error uniformes."""

    def __init__(
        self,
        status_code: int,
        codigo: str,
        mensaje: str,
        detalles: Any = None,
    ) -> None:
        super().__init__(mensaje)
        self.status_code = status_code
        self.codigo = codigo
        self.mensaje = mensaje
        self.detalles = detalles
