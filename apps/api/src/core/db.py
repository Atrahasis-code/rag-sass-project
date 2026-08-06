"""Engine, factoría de sesiones y dependencia de base de datos.

El engine se crea en el `lifespan` de la app y vive en `app.state`: nada de estado
global en tiempo de import, para que cada `create_app()` de los tests sea independiente.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import Request
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def crear_engine(database_url: str) -> AsyncEngine:
    """`pool_pre_ping` descarta conexiones muertas tras un reinicio de `db`."""
    return create_async_engine(database_url, pool_pre_ping=True, future=True)


def crear_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    """Sesión por petición, cerrada al terminar el handler."""
    factoria: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with factoria() as sesion:
        yield sesion
