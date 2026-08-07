"""Redacción de secretos y configuración del log.

`SecretStr` protege el objeto de configuración; esto protege todo lo demás. Un
log es un artefacto que se copia, se reenvía y se indexa: lo que entre ahí en
texto plano hay que darlo por publicado.

La redacción es una red de seguridad, no una licencia para loguear secretos a
propósito.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from src.core.correlacion import FiltroDeCorrelacion

REDACTADO = "***"

# La correlación entre corchetes: es lo que permite reunir todas las líneas de
# una misma petición, y la que devuelve el cuerpo de un error.
FORMATO = "%(asctime)s %(levelname)s %(name)s [%(correlacion)s] %(message)s"

# Credenciales embebidas en una URL: postgresql://usuario:clave@host/base.
# El usuario puede faltar —`redis://:clave@host` es el formato normal de Redis
# con contraseña—, así que la parte de usuario es opcional.
CREDENCIAL_EN_URL = re.compile(r"(?P<inicio>://[^:/@\s]*:)[^@\s]+(?P<fin>@)")

# Cabeceras que llevan la credencial entera como valor.
CABECERA_SENSIBLE = re.compile(
    r"(?i)\b(authorization|proxy-authorization|cookie|set-cookie|x-api-key)(\s*[:=]\s*).+"
)

# Asignaciones cuyo nombre delata el contenido: password=…, "token": "…", API_KEY=…
# El valor se consume entero: entrecomillado hasta la comilla de cierre, y si no,
# hasta el siguiente separador estructural. Cortar en el primer espacio dejaba
# medio secreto en el log —«password = mi clave larga» → «*** clave larga»—, que
# es peor que no redactar, porque el `***` aparenta que ya está tapado.
ASIGNACION_SENSIBLE = re.compile(
    r"(?i)\b(\w*(?:password|passwd|secret|token|api[_-]?key)\w*)"
    r"(\"?\s*[:=]\s*)"
    r"(?:\"[^\"]*\"|'[^']*'|[^,;}\n]+)"
)

_SUSTITUCIONES: tuple[tuple[re.Pattern[str], str], ...] = (
    (CREDENCIAL_EN_URL, rf"\g<inicio>{REDACTADO}\g<fin>"),
    (CABECERA_SENSIBLE, rf"\1\2{REDACTADO}"),
    (ASIGNACION_SENSIBLE, rf"\1\2{REDACTADO}"),
)


def ocultar_credenciales(url: str) -> str:
    """Tapa la contraseña de una URL de conexión conservando host y base."""
    return CREDENCIAL_EN_URL.sub(rf"\g<inicio>{REDACTADO}\g<fin>", url)


def redactar(texto: str) -> str:
    """Devuelve el texto con los valores sensibles reconocibles sustituidos."""
    for patron, reemplazo in _SUSTITUCIONES:
        texto = patron.sub(reemplazo, texto)
    return texto


# Solo para convertir `exc_info` en texto antes de redactarlo.
_FORMATEADOR = logging.Formatter()


class FiltroDeSecretos(logging.Filter):
    """Redacta mensaje, argumentos y traza de cada registro antes de emitirlo."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redactar(record.msg)
        if record.args:
            record.args = _redactar_argumentos(record.args)
        _redactar_traza(record)
        if record.stack_info:
            record.stack_info = redactar(record.stack_info)
        return True


def _redactar_traza(record: logging.LogRecord) -> None:
    """El traceback lo formatea el manejador **después** del filtro.

    Si se deja `exc_info` puesto, el formateador regenera el texto desde la
    excepción y se salta la redacción: hay que dejarlo ya convertido en
    `exc_text` y anular `exc_info`.
    """
    if record.exc_info:
        record.exc_text = redactar(_FORMATEADOR.formatException(record.exc_info))
        record.exc_info = None
    elif record.exc_text:
        record.exc_text = redactar(record.exc_text)


def _redactar_argumentos(args: Any) -> Any:
    """`logger.warning("no pude usar %s", url)` es la fuga más habitual."""
    if isinstance(args, dict):
        return {
            clave: redactar(valor) if isinstance(valor, str) else valor
            for clave, valor in args.items()
        }
    return tuple(redactar(valor) if isinstance(valor, str) else valor for valor in args)


def configurar_logging(nivel: str) -> None:
    """Deja un único manejador en la raíz, con los filtros puestos.

    También los añade a los manejadores de Uvicorn: los instala él por su cuenta
    y no heredan los de la raíz.
    """
    filtros = (FiltroDeSecretos(), FiltroDeCorrelacion())

    manejador = logging.StreamHandler()
    manejador.setFormatter(logging.Formatter(FORMATO))
    for filtro in filtros:
        manejador.addFilter(filtro)

    raiz = logging.getLogger()
    raiz.handlers = [manejador]
    raiz.setLevel(nivel)

    for nombre in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        for existente in logging.getLogger(nombre).handlers:
            _añadir_una_vez(existente, filtros)


def _añadir_una_vez(manejador: logging.Handler, filtros: tuple[logging.Filter, ...]) -> None:
    """`create_app()` corre muchas veces por suite; sin esto se apilan filtros."""
    for filtro in filtros:
        if not any(isinstance(puesto, type(filtro)) for puesto in manejador.filters):
            manejador.addFilter(filtro)
