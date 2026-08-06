"""Fixtures compartidas del arnés de la API.

Aquí vive lo imprescindible para ejercitar la aplicación y el esquema contra los
servicios reales del compose. El arnés completo —paralelismo, esquema por worker,
umbral de cobertura— es US-00-05; esto es el mínimo que US-00-03 necesita.

Los tests de base de datos **no** tocan la base de desarrollo: trabajan sobre una
base aparte (`analytics_test`) que se crea y se migra una vez por sesión. Un test
que hace `downgrade base` sobre la base de dev borra el trabajo de quien lo lanzó.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic.config import Config
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from alembic import command
from src.core.config import cargar_settings
from src.main import create_app

RAIZ_API = Path(__file__).resolve().parents[1]
NOMBRE_BASE_DE_TEST = "analytics_test"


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


# ── Base de datos de test ───────────────────────────────────────────────────


@pytest.fixture(scope="session")
def url_de_test() -> str:
    """Rol de la **aplicación**: es el único sujeto a RLS."""
    url = make_url(cargar_settings().database_url.get_secret_value())
    return url.set(database=NOMBRE_BASE_DE_TEST).render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def url_administradora() -> str:
    """Rol administrador: crea la base, la extensión y el rol de aplicación."""
    url = make_url(_url_de_administracion())
    return url.set(database=NOMBRE_BASE_DE_TEST).render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def url_de_mantenimiento() -> str:
    """`postgres`: no se puede crear una base estando conectado a ella."""
    url = make_url(_url_de_administracion())
    return url.set(database="postgres").render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def base_migrada(
    url_de_test: str, url_administradora: str, url_de_mantenimiento: str
) -> Iterator[str]:
    """Crea la base de test si falta y la deja en `head`.

    Devuelve la URL del rol de aplicación: los tests tienen que ejercitar las
    políticas de RLS, y un superusuario las esquiva por definición.
    """
    asyncio.run(_crear_base_si_falta(url_de_mantenimiento, NOMBRE_BASE_DE_TEST))
    ejecutar_alembic(url_administradora, "upgrade", "head")
    yield url_de_test


def _url_de_administracion() -> str:
    try:
        return os.environ["DATABASE_ADMIN_URL"]
    except KeyError:  # pragma: no cover - depende del entorno, no del código
        pytest.fail("falta DATABASE_ADMIN_URL en el entorno del contenedor")


@pytest.fixture
async def sesion(base_migrada: str) -> AsyncIterator[AsyncSession]:
    """Sesión envuelta en una transacción que se deshace al terminar.

    Aísla los tests sin recrear la base entre uno y otro.
    """
    motor = create_async_engine(base_migrada)
    try:
        async with motor.connect() as conexion:
            transaccion = await conexion.begin()
            fabrica = async_sessionmaker(bind=conexion, expire_on_commit=False)
            async with fabrica() as sesion:
                yield sesion
            await transaccion.rollback()
    finally:
        await motor.dispose()


def ejecutar_alembic(url: str, orden: str, revision: str) -> None:
    """Lanza Alembic contra una URL concreta, sin depender del entorno del proceso."""
    configuracion = Config(str(RAIZ_API / "alembic.ini"))
    configuracion.set_main_option("script_location", str(RAIZ_API / "alembic"))
    configuracion.set_main_option("sqlalchemy.url", url)
    getattr(command, orden)(configuracion, revision)


async def _crear_base_si_falta(url_de_mantenimiento: str, nombre: str) -> None:
    # `CREATE DATABASE` no admite parámetros y no puede ir en una transacción.
    # El nombre es una constante del módulo, no entrada de usuario.
    motor = create_async_engine(url_de_mantenimiento, isolation_level="AUTOCOMMIT")
    try:
        async with motor.connect() as conexion:
            existe = await conexion.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :nombre"), {"nombre": nombre}
            )
            if not existe:
                await conexion.execute(text(f'CREATE DATABASE "{nombre}"'))
    finally:
        await motor.dispose()
