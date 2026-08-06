"""Fixtures compartidas del arnés de la API.

Aquí vive solo lo imprescindible para ejercitar la aplicación contra los servicios
reales del compose. El arnés completo —base de datos de test aislada, transacción
por test, umbral de cobertura— es US-00-05.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from src.main import create_app


@pytest.fixture
def app() -> FastAPI:
    """Instancia nueva por test: `create_app()` no comparte estado entre pruebas."""
    return create_app()


@pytest.fixture
async def cliente(app: FastAPI) -> AsyncIterator[AsyncClient]:
    """Cliente asíncrono con el ciclo de vida de la app ejecutado.

    `LifespanManager` es necesario porque el transporte ASGI de httpx no dispara
    `lifespan` por su cuenta, y ahí es donde se crean el engine y el cliente de Redis.
    """
    try:
        async with LifespanManager(app):
            transporte = ASGITransport(app=app)
            async with AsyncClient(transport=transporte, base_url="http://test") as cliente:
                yield cliente
    finally:
        app.dependency_overrides.clear()
