"""Endpoint de salud: estado real de la API y de sus dependencias.

Lo consume el healthcheck del compose, así que responde `200` siempre que el
proceso esté vivo. Una dependencia caída se reporta en el cuerpo como `degraded`,
no con un 5xx: un `/health` que se cae junto a Postgres no diagnostica nada.
"""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, Depends
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.db import get_db
from src.core.redis import get_redis
from src.schemas.common import ApiResponse, documentar_errores, respuesta
from src.schemas.salud import Chequeos, EstadoDeChequeo, EstadoDeSalud

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])

TIEMPO_LIMITE_S = 2.0

CHEQUEO_OK = "ok"
CHEQUEO_CAIDO = "down"
ESTADO_OK = "ok"
ESTADO_DEGRADADO = "degraded"


async def _comprobar_postgres(sesion: AsyncSession) -> EstadoDeChequeo:
    try:
        async with asyncio.timeout(TIEMPO_LIMITE_S):
            await sesion.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError, TimeoutError):
        # El detalle técnico va al log; el cuerpo de la respuesta no filtra
        # cadenas de conexión ni esquema interno.
        logger.warning("health: Postgres no responde", exc_info=True)
        return CHEQUEO_CAIDO
    return CHEQUEO_OK


async def _comprobar_redis(redis: Redis) -> EstadoDeChequeo:
    try:
        async with asyncio.timeout(TIEMPO_LIMITE_S):
            await redis.ping()
    except (RedisError, OSError, TimeoutError):
        logger.warning("health: Redis no responde", exc_info=True)
        return CHEQUEO_CAIDO
    return CHEQUEO_OK


@router.get(
    "/health",
    summary="Estado de la API y sus dependencias",
    response_model=ApiResponse[EstadoDeSalud],
    # No lleva 422: no recibe entrada que validar.
    responses=documentar_errores(500),
)
async def health(
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> ApiResponse[EstadoDeSalud]:
    chequeos = Chequeos(
        database=await _comprobar_postgres(db),
        redis=await _comprobar_redis(redis),
    )
    todo_sano = all(
        estado == CHEQUEO_OK for estado in chequeos.model_dump().values()
    )

    return respuesta(
        EstadoDeSalud(status=ESTADO_OK if todo_sano else ESTADO_DEGRADADO, checks=chequeos)
    )
