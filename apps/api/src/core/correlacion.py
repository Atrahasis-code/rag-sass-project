"""Identificador de correlación: une lo que ve el cliente con lo que hay en el log.

Un 500 solo dice «algo falló». Con el identificador en la respuesta y en cada
línea de log de esa petición, quien reporta el fallo trae consigo la traza que lo
explica, sin que haya que buscarla por hora aproximada.

El identificador **lo genera el servidor**. Aceptar el de la cabecera del cliente
sería dejarle escribir en nuestro log: basta un salto de línea en el valor para
falsificar una entrada entera.
"""

from __future__ import annotations

import logging
from contextvars import ContextVar
from uuid import uuid4

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

CABECERA_CORRELACION = "X-Request-ID"
SIN_CORRELACION = "-"

_CORRELACION: ContextVar[str] = ContextVar("correlacion", default=SIN_CORRELACION)


def correlacion_actual() -> str:
    """Identificador de la petición en curso, o `-` fuera de una petición."""
    return _CORRELACION.get()


def nueva_correlacion() -> str:
    return uuid4().hex


class MiddlewareDeCorrelacion:
    """Middleware ASGI puro que asigna un identificador a cada petición.

    Puro y no `BaseHTTPMiddleware` por dos razones: `BaseHTTPMiddleware` ejecuta
    el resto de la aplicación en otra tarea, que copia el contexto y deja el
    `ContextVar` fuera del alcance del log; y así el valor sigue disponible
    mientras la excepción sube hasta el manejador.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        correlacion = nueva_correlacion()
        # No se restaura el valor anterior al salir: el manejador de excepciones
        # inesperadas corre **por fuera** de este middleware —Starlette lo pone
        # en el borde de todo— y necesita el identificador después de que la
        # excepción haya pasado por aquí. Cada petición ASGI trae su propia copia
        # del contexto, así que no hay filtración entre peticiones.
        _CORRELACION.set(correlacion)

        async def enviar(mensaje: Message) -> None:
            if mensaje["type"] == "http.response.start":
                # `setdefault`: los manejadores de error ya la ponen ellos, y
                # duplicar la cabecera confunde a los proxies.
                MutableHeaders(scope=mensaje).setdefault(CABECERA_CORRELACION, correlacion)
            await send(mensaje)

        await self.app(scope, receive, enviar)


class FiltroDeCorrelacion(logging.Filter):
    """Pone `correlacion` en cada registro para que el formateador la imprima."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.correlacion = correlacion_actual()
        return True
