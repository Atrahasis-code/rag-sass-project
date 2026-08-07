"""Forma del sobre de respuesta (US-00-04 · CA-1, CA-2).

El sobre es el invariante 4 de `CLAUDE.md`: `{ success, data, error, meta }` en
toda respuesta, con éxito o sin él. Estos tests fijan la forma; los manejadores
de excepción la reutilizan en vez de componerla otra vez.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel
from pydantic import ValidationError as ErrorDePydantic

from src.schemas.common import (
    ApiResponse,
    CampoInvalido,
    Meta,
    respuesta,
    respuesta_de_error,
    respuesta_paginada,
)

CLAVES_DEL_SOBRE = {"success", "data", "error", "meta"}


class Informe(BaseModel):
    id: int
    titulo: str


def test_el_sobre_de_exito_tiene_las_cuatro_claves() -> None:
    cuerpo = respuesta(Informe(id=1, titulo="ventas")).model_dump()

    assert set(cuerpo) == CLAVES_DEL_SOBRE
    assert cuerpo["success"] is True
    assert cuerpo["data"] == {"id": 1, "titulo": "ventas"}
    assert cuerpo["error"] is None
    assert cuerpo["meta"] is None


def test_el_sobre_paginado_declara_total_pagina_y_limite() -> None:
    sobre = respuesta_paginada([Informe(id=1, titulo="ventas")], total=7, page=2, limit=1)

    assert sobre.success is True
    assert sobre.error is None
    assert sobre.meta is not None
    assert sobre.meta.model_dump() == {"total": 7, "page": 2, "limit": 1}


def test_el_sobre_de_error_no_lleva_datos() -> None:
    sobre = respuesta_de_error(
        codigo="no_encontrado",
        mensaje="el informe no existe",
        correlacion="0d4f1c",
    )
    cuerpo = sobre.model_dump()

    assert set(cuerpo) == CLAVES_DEL_SOBRE
    assert cuerpo["success"] is False
    assert cuerpo["data"] is None
    assert cuerpo["meta"] is None
    assert cuerpo["error"]["code"] == "no_encontrado"
    assert cuerpo["error"]["message"] == "el informe no existe"
    assert cuerpo["error"]["correlation_id"] == "0d4f1c"


def test_el_sobre_de_error_enumera_los_campos_invalidos() -> None:
    """CA-3: el cliente tiene que poder señalar el campo, no solo el fallo."""
    sobre = respuesta_de_error(
        codigo="entrada_invalida",
        mensaje="la petición no es válida",
        correlacion="0d4f1c",
        campos=[CampoInvalido(field="limit", message="debe ser mayor que 0")],
    )

    assert sobre.error is not None
    assert sobre.error.fields is not None
    assert sobre.error.fields[0].model_dump() == {
        "field": "limit",
        "message": "debe ser mayor que 0",
    }


@pytest.mark.parametrize(
    ("total", "page", "limit"),
    [
        (-1, 1, 10),  # un total negativo no significa nada
        (0, 0, 10),  # las páginas se cuentan desde 1
        (0, 1, 0),  # un límite de 0 devuelve siempre vacío
    ],
)
def test_meta_rechaza_una_paginacion_imposible(total: int, page: int, limit: int) -> None:
    with pytest.raises(ErrorDePydantic):
        Meta(total=total, page=page, limit=limit)


def test_el_sobre_parametrizado_valida_el_contenido() -> None:
    """`ApiResponse[Informe]` es lo que declara `response_model` en cada endpoint."""
    with pytest.raises(ErrorDePydantic):
        ApiResponse[Informe](success=True, data={"id": "no es un número", "titulo": "x"})
