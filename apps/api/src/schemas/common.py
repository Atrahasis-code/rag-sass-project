"""Sobre de respuesta uniforme: invariante 4 de `CLAUDE.md`.

Toda respuesta de la API —con éxito o con error— tiene la misma forma:

    { "success": bool, "data": …, "error": … | null, "meta": … | null }

Se define **una vez** aquí. Ningún endpoint lo compone a mano ni lo vuelve a
envolver: los éxitos salen de `respuesta()` y `respuesta_paginada()`, y los
errores de los manejadores centrales (`src/core/manejadores.py`).

Los nombres de campo van en inglés porque forman parte del contrato HTTP que
consume el frontend; el código que los rodea sigue en castellano.
"""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import BaseModel, Field

LIMITE_POR_DEFECTO = 50


class Meta(BaseModel):
    """Metadatos de una colección paginada (CA-2)."""

    total: int = Field(ge=0, description="Elementos que cumplen el filtro, no los devueltos")
    page: int = Field(ge=1, description="Página actual, contada desde 1")
    limit: int = Field(ge=1, description="Tamaño de página solicitado")


class CampoInvalido(BaseModel):
    """Un campo de entrada que no pasó la validación."""

    field: str
    message: str


class ErrorDeApi(BaseModel):
    """Cuerpo del error. Nunca lleva `str(e)` crudo ni esquema interno."""

    code: str = Field(description="Identificador estable del error, apto para ramificar")
    message: str = Field(description="Texto accionable para quien usa la API")
    correlation_id: str | None = Field(
        default=None, description="Identificador de la petición, para cruzarla con el log"
    )
    fields: list[CampoInvalido] | None = None


class ApiResponse[T](BaseModel):
    """Sobre genérico. Se parametriza en `response_model`: `ApiResponse[Informe]`."""

    success: bool
    data: T | None = None
    error: ErrorDeApi | None = None
    meta: Meta | None = None


def respuesta[T](data: T, *, meta: Meta | None = None) -> ApiResponse[T]:
    """Sobre de éxito para un recurso simple."""
    return ApiResponse(success=True, data=data, error=None, meta=meta)


def respuesta_paginada[T](
    elementos: Sequence[T],
    *,
    total: int,
    page: int = 1,
    limit: int = LIMITE_POR_DEFECTO,
) -> ApiResponse[list[T]]:
    """Sobre de éxito para una colección: `meta` siempre con total, página y límite.

    `total` es cuántos elementos hay tras aplicar el filtro, no cuántos van en
    esta página: sin él el cliente no puede pintar la paginación.
    """
    return ApiResponse(
        success=True,
        data=list(elementos),
        error=None,
        meta=Meta(total=total, page=page, limit=limit),
    )


def respuesta_de_error(
    *,
    codigo: str,
    mensaje: str,
    correlacion: str | None = None,
    campos: Sequence[CampoInvalido] = (),
) -> ApiResponse[None]:
    """Sobre de error. `data` va a `null`: un error no trae datos parciales."""
    return ApiResponse(
        success=False,
        data=None,
        error=ErrorDeApi(
            code=codigo,
            message=mensaje,
            correlation_id=correlacion,
            fields=list(campos) or None,
        ),
        meta=None,
    )
