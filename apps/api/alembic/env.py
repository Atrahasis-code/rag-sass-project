"""Entorno de Alembic.

La URL sale de `DATABASE_ADMIN_URL` salvo que el llamante fije `sqlalchemy.url`
en la configuración —es lo que hacen los tests para migrar su propia base—. Las
migraciones no usan las credenciales de la API: crear la extensión `vector` y el
rol de aplicación pide privilegios que la API no debe tener.
"""

from __future__ import annotations

import asyncio
import os
from logging.config import fileConfig

from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context
from src.models import Base

config = context.config

if config.config_file_name is not None:
    # `disable_existing_loggers=False` a propósito: por defecto `fileConfig`
    # apaga todo logger que no aparezca en el .ini. Cuando Alembic se invoca
    # desde dentro del proceso —el arnés de tests lo hace— eso deja mudos a los
    # loggers de la aplicación durante el resto de la ejecución.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def url_de_destino() -> str:
    configurada = config.get_main_option("sqlalchemy.url")
    if configurada:
        return configurada
    try:
        return os.environ["DATABASE_ADMIN_URL"]
    except KeyError:  # pragma: no cover - depende del entorno, no del código
        raise RuntimeError(
            "falta DATABASE_ADMIN_URL: las migraciones se conectan con el rol "
            "administrador, no con el de la aplicación. Ver .env.example"
        ) from None


def ejecutar_migraciones_sin_conexion() -> None:
    """Modo «offline»: genera el SQL sin tocar la base."""
    context.configure(
        url=url_de_destino(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def _migrar(conexion: Connection) -> None:
    context.configure(
        connection=conexion,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def _ejecutar_con_conexion() -> None:
    motor = create_async_engine(url_de_destino(), poolclass=None)
    try:
        async with motor.connect() as conexion:
            await conexion.run_sync(_migrar)
    finally:
        await motor.dispose()


def ejecutar_migraciones_con_conexion() -> None:
    asyncio.run(_ejecutar_con_conexion())


if context.is_offline_mode():
    ejecutar_migraciones_sin_conexion()
else:
    ejecutar_migraciones_con_conexion()
