"""Construcción de la aplicación FastAPI.

Se arranca con `uvicorn src.main:create_app --factory`. No hay `app` a nivel de
módulo a propósito: nada de estado global en tiempo de import
(`.claude/docs/backend.md`).
"""

from __future__ import annotations

import asyncio
import logging
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.core.config import ConfiguracionInvalida, Settings, cargar_settings
from src.core.correlacion import CABECERA_CORRELACION, MiddlewareDeCorrelacion
from src.core.db import crear_engine, crear_session_factory
from src.core.logging import configurar_logging
from src.core.manejadores import MiddlewareDeErrores, registrar_manejadores
from src.core.redis import crear_redis
from src.routers import health

logger = logging.getLogger(__name__)

METODOS_PERMITIDOS = ["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"]
CABECERAS_PERMITIDAS = ["Authorization", "Content-Type"]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Abre y cierra los recursos compartidos: engine de Postgres y cliente de Redis.

    Ninguno de los dos abre conexión aquí —ambos son perezosos—, así que la API
    arranca aunque una dependencia tarde en estar lista y `/health` puede
    reportarlo en vez de morir en el arranque.
    """
    settings: Settings = app.state.settings

    engine = crear_engine(settings.database_url.get_secret_value())
    app.state.engine = engine
    app.state.session_factory = crear_session_factory(engine)
    app.state.redis = crear_redis(settings.redis_url.get_secret_value())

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
    """Construye la app. Si la configuración no valida, el proceso muere aquí."""
    try:
        settings = settings or cargar_settings()
    except ConfiguracionInvalida as fallo:
        # A stderr y no por el logger: esto ocurre antes de configurarlo, y el
        # operador tiene que verlo aunque no haya llegado a haber log.
        print(str(fallo), file=sys.stderr)
        raise SystemExit(1) from None

    configurar_logging(settings.log_level)

    app = FastAPI(
        title="Analytics SaaS RAG API",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = settings

    # El orden importa: lo último que se añade queda por fuera. De fuera adentro,
    # CORS → correlación → errores, para que un 500 salga por las mismas capas
    # que cualquier otra respuesta: con sus cabeceras CORS y su `X-Request-ID`.
    app.add_middleware(MiddlewareDeErrores)
    app.add_middleware(MiddlewareDeCorrelacion)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origenes_cors,
        allow_credentials=True,
        allow_methods=METODOS_PERMITIDOS,
        allow_headers=CABECERAS_PERMITIDAS,
        expose_headers=[CABECERA_CORRELACION],
    )

    registrar_manejadores(app)
    app.include_router(health.router)
    return app
