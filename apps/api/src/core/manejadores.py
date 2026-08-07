"""Traducción central de excepciones a respuestas (US-00-04 · CA-3 a CA-6).

Cuatro manejadores cubren todo lo que puede salir de un endpoint:

| Excepción                 | Respuesta                                   |
|---------------------------|---------------------------------------------|
| `DomainError`             | el código que declara la excepción          |
| `RequestValidationError`  | 422 con el campo que falló                  |
| `HTTPException`           | el código que traiga, con el sobre uniforme |
| cualquier otra            | 500 genérico + identificador de correlación |

La regla que las une: **lo accionable va al cliente, lo técnico al log**. Un
error de asyncpg o del proveedor de LLM lleva la consulta entera, nombres de
columna y a veces la cadena de conexión; nada de eso cruza el borde HTTP.

Lo imprevisto lo atrapa `MiddlewareDeErrores` y no el manejador que registra
Starlette: ver su docstring, porque la diferencia se nota en el navegador.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as ExcepcionHTTP
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.core.correlacion import CABECERA_CORRELACION, correlacion_actual
from src.core.errors import DomainError
from src.core.logging import redactar
from src.schemas.common import ApiResponse, CampoInvalido, respuesta_de_error

logger = logging.getLogger(__name__)

CODIGO_INTERNO = "error_interno"
MENSAJE_INTERNO = (
    "No hemos podido completar la petición. Vuelve a intentarlo y, si el problema "
    "persiste, cita el identificador de correlación."
)

CODIGO_DE_VALIDACION = "entrada_invalida"
MENSAJE_DE_VALIDACION = "La petición no es válida: revisa los campos indicados."

ESTADO_INTERNO = 500
PRIMER_ESTADO_DE_SERVIDOR = 500

# Código estable por estado HTTP, para que el cliente ramifique por `code` y no
# por el texto del mensaje.
CODIGOS_POR_ESTADO = {
    400: "peticion_invalida",
    401: "no_autenticado",
    403: "acceso_denegado",
    404: "no_encontrado",
    405: "metodo_no_permitido",
    409: "conflicto",
    413: "peticion_demasiado_grande",
    415: "formato_no_soportado",
    422: CODIGO_DE_VALIDACION,
    429: "cuota_superada",
    503: "servicio_no_disponible",
}
CODIGO_HTTP_GENERICO = "error_http"

# `loc` de Pydantic empieza por dónde estaba el dato; el cliente quiere el campo.
ORIGENES_DE_ENTRADA = frozenset({"body", "query", "path", "header", "cookie"})
# Un cuerpo ilegible falla antes de poder atribuirse a ningún campo concreto.
CAMPO_SIN_LOCALIZAR = "petición"


def registrar_manejadores(app: FastAPI) -> None:
    """Engancha los cuatro manejadores. Se llama una vez, desde `create_app()`."""
    app.add_exception_handler(DomainError, _manejar_dominio)
    app.add_exception_handler(RequestValidationError, _manejar_validacion)
    app.add_exception_handler(ExcepcionHTTP, _manejar_http)
    # Última red: cubre lo que reviente en un middleware por fuera del nuestro.
    # Lo normal lo atrapa antes `MiddlewareDeErrores`.
    app.add_exception_handler(Exception, _manejar_inesperado)


class MiddlewareDeErrores:
    """Convierte en respuesta lo que reviente por debajo, sin salir de la pila.

    Starlette saca el manejador de `Exception` de la pila de middlewares y lo
    instala en `ServerErrorMiddleware`, que envuelve **todo** —también a CORS—.
    Su respuesta, por tanto, se emite por fuera de `CORSMiddleware` y sale sin
    `Access-Control-Allow-Origin`: el navegador la bloquea y el frontend recibe
    un `TypeError: Failed to fetch` en vez del sobre, justo cuando el sobre
    llevaba el identificador con el que buscar la traza.

    Atrapando aquí, dentro de CORS, la respuesta sale por las mismas capas que
    cualquier otra.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        empezada = False

        async def enviar(mensaje: Message) -> None:
            nonlocal empezada
            if mensaje["type"] == "http.response.start":
                empezada = True
            await send(mensaje)

        try:
            await self.app(scope, receive, enviar)
        except Exception as fallo:
            if empezada:
                # La respuesta ya va por el cable —un stream a medias— y su
                # estado ya se envió: no hay forma de convertirla en un 500.
                # Que suba y la registre el servidor.
                raise
            respuesta = await _manejar_inesperado(Request(scope, receive), fallo)
            await respuesta(scope, receive, send)


async def _manejar_dominio(peticion: Request, excepcion: DomainError) -> Response:
    if excepcion.estado_http >= PRIMER_ESTADO_DE_SERVIDOR:
        logger.error(
            "fallo de dominio %s en %s", excepcion.codigo, peticion.url.path, exc_info=excepcion
        )
    else:
        logger.info("fallo de dominio %s en %s", excepcion.codigo, peticion.url.path)

    return _responder(
        respuesta_de_error(
            codigo=excepcion.codigo,
            mensaje=excepcion.mensaje,
            correlacion=correlacion_actual(),
            campos=excepcion.campos,
        ),
        excepcion.estado_http,
    )


async def _manejar_validacion(peticion: Request, excepcion: RequestValidationError) -> Response:
    campos = _campos_invalidos(excepcion.errors())
    logger.info(
        "entrada inválida en %s: %s",
        peticion.url.path,
        ", ".join(campo.field for campo in campos),
    )

    return _responder(
        respuesta_de_error(
            codigo=CODIGO_DE_VALIDACION,
            mensaje=MENSAJE_DE_VALIDACION,
            correlacion=correlacion_actual(),
            campos=campos,
        ),
        422,
    )


async def _manejar_http(peticion: Request, excepcion: ExcepcionHTTP) -> Response:
    mensaje = _mensaje_http(excepcion)
    if excepcion.status_code >= PRIMER_ESTADO_DE_SERVIDOR:
        # Un `detail` de 5xx suele arrastrar el error de origen entero
        # —«upstream failed: postgresql://usuario:clave@db…»—, así que se queda
        # en el log y al cliente le va el mensaje genérico. Para un 5xx con
        # texto propio está `UpstreamError`, que lo escribe quien lo lanza.
        logger.error(
            "error HTTP %s en %s: %s", excepcion.status_code, peticion.url.path, excepcion.detail
        )
        mensaje = MENSAJE_INTERNO

    return _responder(
        respuesta_de_error(
            codigo=CODIGOS_POR_ESTADO.get(excepcion.status_code, CODIGO_HTTP_GENERICO),
            mensaje=mensaje,
            correlacion=correlacion_actual(),
        ),
        excepcion.status_code,
        # `Allow` en un 405 y `WWW-Authenticate` en un 401 son parte del
        # protocolo: el sobre uniforme no puede costarlas.
        cabeceras=excepcion.headers,
    )


async def _manejar_inesperado(peticion: Request, excepcion: Exception) -> Response:
    correlacion = correlacion_actual()
    # La correlación va en el mensaje y no solo en el formato del log: así
    # sobrevive a que alguien cambie el formateador.
    logger.error(
        "fallo no controlado en %s %s (correlación %s)",
        peticion.method,
        peticion.url.path,
        correlacion,
        exc_info=excepcion,
    )

    return _responder(
        respuesta_de_error(
            codigo=CODIGO_INTERNO,
            mensaje=MENSAJE_INTERNO,
            correlacion=correlacion,
        ),
        ESTADO_INTERNO,
    )


def _responder(
    sobre: ApiResponse[None], estado: int, *, cabeceras: dict[str, str] | None = None
) -> JSONResponse:
    completas = dict(cabeceras or {})
    # El middleware de correlación no envuelve al manejador de excepciones
    # inesperadas, así que la cabecera se pone aquí y allí se respeta.
    completas.setdefault(CABECERA_CORRELACION, correlacion_actual())
    return JSONResponse(
        status_code=estado, content=sobre.model_dump(mode="json"), headers=completas
    )


def _mensaje_http(excepcion: ExcepcionHTTP) -> str:
    """`detail` puede ser cualquier cosa; al cliente solo le sale texto."""
    if isinstance(excepcion.detail, str) and excepcion.detail:
        return excepcion.detail
    return CODIGOS_POR_ESTADO.get(excepcion.status_code, CODIGO_HTTP_GENERICO)


def _campos_invalidos(errores: Sequence[Mapping[str, Any]]) -> list[CampoInvalido]:
    """Solo `loc` y `msg`.

    El error de Pydantic también trae `input` —el valor recibido— y `ctx`.
    Devolverlos rebotaría al cliente lo que envió, que puede ser una contraseña
    escrita en el campo equivocado, y de ahí pasaría a cualquier log intermedio.

    `msg` se redacta porque no siempre lo escribe Pydantic: un `field_validator`
    propio que haga `raise ValueError(f"... {valor!r}")` mete ahí el valor
    recibido. La regla sigue siendo **no interpolar el valor en el mensaje**;
    esto es la red por debajo.
    """
    return [
        CampoInvalido(
            field=_nombre_del_campo(error.get("loc") or ()),
            message=redactar(str(error.get("msg", MENSAJE_DE_VALIDACION))),
        )
        for error in errores
    ]


def _nombre_del_campo(loc: Sequence[object]) -> str:
    """`("body", "filtros", 0, "desde")` → `filtros.0.desde`."""
    partes = list(loc)
    if not partes:
        return CAMPO_SIN_LOCALIZAR
    if len(partes) > 1 and partes[0] in ORIGENES_DE_ENTRADA:
        partes = partes[1:]
    return ".".join(str(parte) for parte in partes)
