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
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as ExcepcionHTTP

from src.core.correlacion import CABECERA_CORRELACION, correlacion_actual
from src.core.errors import DomainError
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
    # Starlette lo instala en el borde exterior: responde esto y vuelve a lanzar
    # la excepción para que el servidor la registre por su cuenta.
    app.add_exception_handler(Exception, _manejar_inesperado)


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
    if excepcion.status_code >= PRIMER_ESTADO_DE_SERVIDOR:
        logger.error("error HTTP %s en %s", excepcion.status_code, peticion.url.path)

    return _responder(
        respuesta_de_error(
            codigo=CODIGOS_POR_ESTADO.get(excepcion.status_code, CODIGO_HTTP_GENERICO),
            mensaje=_mensaje_http(excepcion),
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
    """
    return [
        CampoInvalido(
            field=_nombre_del_campo(error.get("loc") or ()),
            message=str(error.get("msg", MENSAJE_DE_VALIDACION)),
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
