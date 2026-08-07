"""Humo del arnés de pytest (US-00-05 · CA-1).

Si esto falla, no falla una funcionalidad: falla la capacidad de escribir un test
que falle, que es lo que sostiene el flujo RED → GREEN → refactor del resto del
proyecto.
"""

from __future__ import annotations

import asyncio

from fastapi import FastAPI
from httpx import AsyncClient

from src.core.config import Settings


def test_la_fixture_de_app_construye_la_aplicacion(app: FastAPI) -> None:
    """Construirla exige que la configuración del contenedor valide de verdad."""
    assert isinstance(app, FastAPI)
    assert isinstance(app.state.settings, Settings)


async def test_los_tests_asincronos_corren_sin_marcarlos() -> None:
    """`asyncio_mode = "auto"`: sin él haría falta un `@pytest.mark.asyncio` por test."""
    await asyncio.sleep(0)

    assert asyncio.get_running_loop() is not None


async def test_el_cliente_ejecuta_el_ciclo_de_vida(cliente: AsyncClient) -> None:
    """El engine y el cliente de Redis se crean en `lifespan`, no al importar."""
    respuesta = await cliente.get("/health")

    assert respuesta.status_code == 200


async def test_las_dependencias_sobrescritas_no_se_filtran(app: FastAPI) -> None:
    """Cada test recibe una app nueva; lo que sobrescriba otro no llega aquí."""
    assert app.dependency_overrides == {}
