"""Redacción de secretos en el log (US-00-02 · CA-4).

`SecretStr` protege el objeto de configuración, pero no lo que alguien loguea a
mano: una cadena de conexión, una cabecera `Authorization` o un cuerpo de
petición acaban en el log en texto plano si nadie los tapa antes.
"""

from __future__ import annotations

import logging
import sys

import pytest

from src.core.logging import FiltroDeSecretos, configurar_logging, redactar


@pytest.mark.parametrize(
    ("texto", "secreto"),
    [
        (
            "conectando a postgresql+asyncpg://analytics:sup3rs3cr3ta@db:5432/analytics",
            "sup3rs3cr3ta",
        ),
        ("cabecera Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abc", "eyJhbGciOiJIUzI1NiJ9.abc"),
        ("Cookie: sesion=valor_de_sesion_privado", "valor_de_sesion_privado"),
        ('{"password": "contrasena_del_usuario"}', "contrasena_del_usuario"),
        ("api_key=clave_del_proveedor", "clave_del_proveedor"),
        ("JWT_SECRET=el_secreto_de_firma", "el_secreto_de_firma"),
        # Sin usuario: el formato normal de un Redis con contraseña.
        ("redis://:solo_la_clave@redis:6379/0", "solo_la_clave"),
        # Con espacios: cortar en el primero dejaba medio secreto en el log.
        ("password = mi clave con espacios", "mi clave con espacios"),
        ('{"token": "dos palabras"}', "dos palabras"),
    ],
)
def test_redactar_tapa_el_valor_y_conserva_el_contexto(texto: str, secreto: str) -> None:
    redactado = redactar(texto)

    assert secreto not in redactado
    assert "***" in redactado


def test_redactar_no_toca_lo_que_no_es_secreto() -> None:
    texto = "GET /health 200 en 3 ms"

    assert redactar(texto) == texto


def test_el_filtro_redacta_el_mensaje_del_registro() -> None:
    filtro = FiltroDeSecretos()
    registro = logging.LogRecord(
        name="prueba",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg="fallo conectando a redis://usuario:clave_de_redis@redis:6379/0",
        args=(),
        exc_info=None,
    )

    filtro.filter(registro)

    assert "clave_de_redis" not in registro.getMessage()


def test_el_filtro_redacta_la_traza_de_la_excepcion() -> None:
    """El traceback lo formatea el manejador después del filtro: hay que adelantarlo."""
    filtro = FiltroDeSecretos()
    url = "postgresql+asyncpg://analytics:clave_en_la_traza@db:5432/analytics"

    try:
        raise RuntimeError(f"no pude conectar a {url}")
    except RuntimeError:
        registro = logging.LogRecord(
            name="prueba",
            level=logging.ERROR,
            pathname=__file__,
            lineno=1,
            msg="fallo de conexión",
            args=(),
            exc_info=sys.exc_info(),
        )

    filtro.filter(registro)

    assert registro.exc_text is not None
    assert "clave_en_la_traza" not in registro.exc_text
    # La traza sigue sirviendo: se anuló `exc_info` para que el manejador no la
    # regenere sin filtrar, no para perderla.
    assert "RuntimeError" in registro.exc_text
    assert registro.exc_info is None


def test_el_filtro_redacta_los_argumentos_con_nombre() -> None:
    filtro = FiltroDeSecretos()
    registro = logging.LogRecord(
        name="prueba",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg="no pude conectar a %(destino)s",
        # Tupla de un elemento: es como `logging` recibe un mapa de argumentos y
        # lo desenvuelve, igual que en `logger.warning(msg, {...})`.
        args=({"destino": "postgresql://analytics:clave_con_nombre@db:5432/analytics"},),
        exc_info=None,
    )

    filtro.filter(registro)

    assert "clave_con_nombre" not in registro.getMessage()


def test_el_filtro_redacta_tambien_los_argumentos_del_registro() -> None:
    """El patrón `logger.warning("no pude usar %s", url)` es el que más se escapa."""
    filtro = FiltroDeSecretos()
    registro = logging.LogRecord(
        name="prueba",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg="no pude conectar a %s",
        args=("postgresql://analytics:clave_de_postgres@db:5432/analytics",),
        exc_info=None,
    )

    filtro.filter(registro)

    assert "clave_de_postgres" not in registro.getMessage()


def test_configurar_logging_no_apila_filtros_en_uvicorn() -> None:
    """`create_app()` corre muchas veces por suite; cada pasada añadía otro filtro."""
    acceso = logging.getLogger("uvicorn.access")
    manejador = logging.StreamHandler()
    acceso.addHandler(manejador)

    try:
        for _ in range(5):
            configurar_logging("INFO")
        puestos = [f for f in manejador.filters if isinstance(f, FiltroDeSecretos)]
    finally:
        acceso.removeHandler(manejador)

    assert len(puestos) == 1
