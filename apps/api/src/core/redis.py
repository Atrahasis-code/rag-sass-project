"""Cliente de Redis y su dependencia.

Igual que el engine de Postgres: se construye en el `lifespan` y se comparte por
`app.state`. El cliente de `redis.asyncio` gestiona su propio pool de conexiones,
así que una única instancia por proceso es lo correcto.
"""

from __future__ import annotations

from fastapi import Request
from redis.asyncio import Redis


def crear_redis(redis_url: str) -> Redis:
    return Redis.from_url(redis_url, encoding="utf-8", decode_responses=True)


async def get_redis(request: Request) -> Redis:
    return request.app.state.redis
