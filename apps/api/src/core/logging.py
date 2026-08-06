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

REDACTADO = "***"

# Credenciales embebidas en una URL: postgresql://usuario:clave@host/base
CREDENCIAL_EN_URL = re.compile(r"(?P<inicio>://[^:/@\s]+:)[^@\s]+(?P<fin>@)")

# Cabeceras que llevan la credencial entera como valor.
CABECERA_SENSIBLE = re.compile(
    r"(?i)\b(authorization|proxy-authorization|cookie|set-cookie|x-api-key)(\s*[:=]\s*).+"
)

# Asignaciones cuyo nombre delata el contenido: password=…, "token": "…", API_KEY=…
ASIGNACION_SENSIBLE = re.compile(
    r"(?i)\b(\w*(?:password|passwd|secret|token|api[_-]?key)\w*)(\"?\s*[:=]\s*\"?)[^\s\",;}]+"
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


class FiltroDeSecretos(logging.Filter):
    """Redacta el mensaje y los argumentos de cada registro antes de emitirlo."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redactar(record.msg)
        if record.args:
            record.args = _redactar_argumentos(record.args)
        return True


def _redactar_argumentos(args: Any) -> Any:
    """`logger.warning("no pude usar %s", url)` es la fuga más habitual."""
    if isinstance(args, dict):
        return {
            clave: redactar(valor) if isinstance(valor, str) else valor
            for clave, valor in args.items()
        }
    return tuple(redactar(valor) if isinstance(valor, str) else valor for valor in args)


def configurar_logging(nivel: str) -> None:
    """Deja un único manejador en la raíz, con el filtro puesto.

    También lo añade a los manejadores de Uvicorn: los instala él por su cuenta y
    no heredan el de la raíz.
    """
    filtro = FiltroDeSecretos()

    manejador = logging.StreamHandler()
    manejador.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    manejador.addFilter(filtro)

    raiz = logging.getLogger()
    raiz.handlers = [manejador]
    raiz.setLevel(nivel)

    for nombre in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        for existente in logging.getLogger(nombre).handlers:
            existente.addFilter(filtro)
