"""Construcción de la aplicación FastAPI.

Se arranca con `uvicorn src.main:create_app --factory`. No hay `app` a nivel de
módulo a propósito: nada de estado global en tiempo de import
(`.claude/docs/backend.md`).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.core.config import Settings, get_settings
from src.core.db import crear_engine, crear_session_factory
from src.core.redis import crear_redis
from src.routers import health

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Abre y cierra los recursos compartidos: engine de Postgres y cliente de Redis.

    Ninguno de los dos abre conexión aquí —ambos son perezosos—, así que la API
    arranca aunque una dependencia tarde en estar lista y `/health` puede
    reportarlo en vez de morir en el arranque.
    """
    settings: Settings = app.state.settings

    engine = crear_engine(settings.database_url)
    app.state.engine = engine
    app.state.session_factory = crear_session_factory(engine)
    app.state.redis = crear_redis(settings.redis_url)

    try:
        yield
    finally:
        # Se cierran los dos pase lo que pase: si `aclose()` de Redis lanza,
        # un cierre secuencial dejaría el pool de Postgres sin liberar en cada
        # apagado del proceso.
        resultados = await asyncio.gather(
            app.state.redis.aclose(),
            engine.dispose(),
            return_exceptions=True,
        )
        for fallo in (r for r in resultados if isinstance(r, BaseException)):
            logger.warning("fallo al cerrar un recurso compartido", exc_info=fallo)


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(
        title="Analytics SaaS RAG API",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = settings or get_settings()
    app.include_router(health.router)
    return app
