"""Redacción de secretos en el log (US-00-02 · CA-4).

`SecretStr` protege el objeto de configuración, pero no lo que alguien loguea a
mano: una cadena de conexión, una cabecera `Authorization` o un cuerpo de
petición acaban en el log en texto plano si nadie los tapa antes.
"""

from __future__ import annotations

import logging

import pytest

from src.core.logging import FiltroDeSecretos, redactar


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
