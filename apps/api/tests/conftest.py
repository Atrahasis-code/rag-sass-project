"""Fixtures compartidas del arnés de la API.

Todo corre contra los servicios reales del compose: el mismo Postgres que usa
desarrollo, con `pgvector` y con RLS. Nunca contra SQLite, donde ni los tipos ni
el comportamiento transaccional se parecen a lo que habrá en producción.

Los tests de base de datos **no** tocan la base de desarrollo: trabajan sobre una
base aparte (`analytics_test`, o `analytics_test_gw0` y hermanas al paralelizar)
que se crea y se migra una vez por sesión. Un test que hace `downgrade base`
sobre la base de dev borra el trabajo de quien lo lanzó.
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
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from alembic import command
from src.core.config import cargar_settings
from src.main import create_app
from tests.factorias import DosTenants, crear_tenant_con_usuario

RAIZ_API = Path(__file__).resolve().parents[1]
NOMBRE_BASE_DE_TEST = "analytics_test"


def nombre_de_la_base() -> str:
    """Una base por worker de `pytest-xdist`, o la de siempre si no lo hay.

    `PYTEST_XDIST_WORKER` vale `gw0`, `gw1`… en cada worker y no existe fuera de
    ellos. Compartir base entre workers no es lento: es incorrecto — el rollback
    de uno cierra la transacción bajo los pies de otro, y `downgrade base` de un
    test de migraciones se lleva por delante lo que los demás estén leyendo.
    """
    worker = os.environ.get("PYTEST_XDIST_WORKER")
    return f"{NOMBRE_BASE_DE_TEST}_{worker}" if worker else NOMBRE_BASE_DE_TEST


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
    return url.set(database=nombre_de_la_base()).render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def url_administradora() -> str:
    """Rol administrador: crea la base, la extensión y el rol de aplicación."""
    url = make_url(_url_de_administracion())
    return url.set(database=nombre_de_la_base()).render_as_string(hide_password=False)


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
    asyncio.run(_crear_base_si_falta(url_de_mantenimiento, nombre_de_la_base()))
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


@pytest.fixture
async def dos_tenants(sesion: AsyncSession) -> DosTenants:
    """Dos tenants con un usuario cada uno, para los tests de fuga.

    Es la fixture que usarán E01 a E06: un test de fuga que tiene que sembrar
    sus dos tenants a mano acaba no escribiéndose.
    """
    return DosTenants(
        a=await crear_tenant_con_usuario(sesion, nombre="Acme"),
        b=await crear_tenant_con_usuario(sesion, nombre="Globex"),
    )


def ejecutar_alembic(url: str, orden: str, revision: str) -> None:
    """Lanza Alembic contra una URL concreta, sin depender del entorno del proceso."""
    configuracion = Config(str(RAIZ_API / "alembic.ini"))
    configuracion.set_main_option("script_location", str(RAIZ_API / "alembic"))
    configuracion.set_main_option("sqlalchemy.url", url)
    getattr(command, orden)(configuracion, revision)


async def _crear_base_si_falta(url_de_mantenimiento: str, nombre: str) -> None:
    """Crea la base del worker, tolerando que dieciséis arranquen a la vez.

    Dos detalles que solo se notan en paralelo:

    - `TEMPLATE template0`. Por defecto Postgres copia `template1`, y copiar una
      base exige que nadie esté conectado a ella: con varios workers creando su
      base a la vez, uno se lleva un «source database is being accessed by other
      users» y se queda sin base. A `template0` no se conecta nadie nunca.
    - `DuplicateDatabase` no es un error aquí. Comprobar y crear después es un
      check-then-act: entre las dos operaciones otro worker puede haberla creado,
      y que exista es exactamente lo que queríamos.
    """
    # `CREATE DATABASE` no admite parámetros y no puede ir en una transacción.
    # El nombre sale de una constante y del identificador del worker, no de
    # entrada de usuario.
    motor = create_async_engine(url_de_mantenimiento, isolation_level="AUTOCOMMIT")
    try:
        async with motor.connect() as conexion:
            existe = await conexion.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :nombre"), {"nombre": nombre}
            )
            if existe:
                return
            try:
                await conexion.execute(text(f'CREATE DATABASE "{nombre}" TEMPLATE template0'))
            except DBAPIError as fallo:
                if not _es_base_duplicada(fallo):
                    raise
    finally:
        await motor.dispose()


def _es_base_duplicada(fallo: DBAPIError) -> bool:
    # 42P04 es `duplicate_database`. Se mira el SQLSTATE y no el texto, que
    # depende del idioma del servidor.
    return getattr(fallo.orig, "sqlstate", None) == "42P04"
