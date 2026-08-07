"""Traducción de las excepciones de dominio a HTTP (US-00-04 · CA-4).

Cada excepción sabe con qué código se responde. El router no captura ninguna: el
manejador central lee `estado_http` y compone el sobre.
"""

from __future__ import annotations

import pytest

from src.core.errors import (
    DomainError,
    NotFoundError,
    PermissionDeniedError,
    QuotaExceededError,
    UpstreamError,
    ValidationError,
)
from src.schemas.common import CampoInvalido

EXCEPCIONES = (
    (NotFoundError, 404),
    (PermissionDeniedError, 403),
    (ValidationError, 422),
    (QuotaExceededError, 429),
    (UpstreamError, 502),
)


@pytest.mark.parametrize(("excepcion", "estado"), EXCEPCIONES)
def test_cada_excepcion_declara_el_codigo_http_que_le_toca(
    excepcion: type[DomainError], estado: int
) -> None:
    assert excepcion("mensaje para el cliente").estado_http == estado


@pytest.mark.parametrize(("excepcion", "_estado"), EXCEPCIONES)
def test_toda_excepcion_del_dominio_desciende_de_domain_error(
    excepcion: type[DomainError], _estado: int
) -> None:
    """Un solo manejador las cubre todas; las historias siguientes añaden subclases."""
    assert issubclass(excepcion, DomainError)


def test_el_codigo_de_error_distingue_una_excepcion_de_otra() -> None:
    codigos = {excepcion.codigo for excepcion, _ in EXCEPCIONES}

    assert len(codigos) == len(EXCEPCIONES)


def test_el_mensaje_queda_accesible_para_el_manejador() -> None:
    fallo = NotFoundError("el informe no existe")

    assert fallo.mensaje == "el informe no existe"
    assert str(fallo) == "el informe no existe"


def test_la_validacion_de_dominio_transporta_los_campos_invalidos() -> None:
    fallo = ValidationError(
        "la petición no es válida",
        campos=[CampoInvalido(field="limit", message="debe ser mayor que 0")],
    )

    assert [campo.field for campo in fallo.campos] == ["limit"]


def test_una_excepcion_de_dominio_sin_campos_no_inventa_ninguno() -> None:
    assert NotFoundError("el informe no existe").campos == ()
