"""Integración de `/health` contra el Postgres y el Redis reales del compose.

US-00-01 · CA-2: el endpoint refleja el estado real de sus dependencias.
Un servicio caído se reporta como degradado, nunca como 500: si `/health` se cae
con la dependencia, deja de servir para diagnosticar justo cuando hace falta.
"""

from __future__ import annotations

from fastapi import FastAPI
from httpx import AsyncClient
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.exc import SQLAlchemyError

from src.core.db import get_db
from src.core.redis import get_redis

CLAVES_DEL_SOBRE = {"success", "data", "error", "meta"}


class SesionCaida:
    """Doble de `AsyncSession` que simula Postgres sin aceptar conexiones."""

    async def execute(self, *_args: object, **_kwargs: object) -> None:
        raise SQLAlchemyError("postgres no acepta conexiones")


class RedisCaido:
    """Doble del cliente de Redis que simula el servicio sin responder."""

    async def ping(self) -> None:
        raise RedisConnectionError("redis no acepta conexiones")


async def test_health_responde_200_con_postgres_y_redis_sanos(cliente: AsyncClient) -> None:
    respuesta = await cliente.get("/health")

    assert respuesta.status_code == 200
    datos = respuesta.json()["data"]
    assert datos["status"] == "ok"
    assert datos["checks"] == {"database": "ok", "redis": "ok"}


async def test_health_respeta_el_sobre_uniforme(cliente: AsyncClient) -> None:
    """Invariante 4 de CLAUDE.md. US-00-04 lo generaliza a toda la API."""
    cuerpo = (await cliente.get("/health")).json()

    assert set(cuerpo) == CLAVES_DEL_SOBRE
    assert cuerpo["success"] is True
    assert cuerpo["error"] is None


async def test_health_reporta_degradado_cuando_redis_no_responde(
    app: FastAPI, cliente: AsyncClient
) -> None:
    app.dependency_overrides[get_redis] = RedisCaido

    respuesta = await cliente.get("/health")

    assert respuesta.status_code == 200
    datos = respuesta.json()["data"]
    assert datos["status"] == "degraded"
    assert datos["checks"] == {"database": "ok", "redis": "down"}


async def test_health_reporta_degradado_cuando_postgres_no_responde(
    app: FastAPI, cliente: AsyncClient
) -> None:
    app.dependency_overrides[get_db] = SesionCaida

    respuesta = await cliente.get("/health")

    assert respuesta.status_code == 200
    datos = respuesta.json()["data"]
    assert datos["status"] == "degraded"
    assert datos["checks"] == {"database": "down", "redis": "ok"}
