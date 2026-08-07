"""Ciclo completo de migración sobre datos de semilla (US-00-03 · CA-1, CA-2).

`downgrade` sobre una base vacía no prueba nada: los problemas aparecen cuando hay
filas, claves foráneas que respetar y una extensión que soltar. Por eso el ciclo se
hace con las semillas cargadas.

Las semillas entran con el rol de la aplicación —el camino real, sujeto a RLS— y
se cuentan con el administrador, que es el único que ve todos los tenants a la vez.
"""

from __future__ import annotations

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from src.seeds import TENANTS_DE_SEMILLA, sembrar
from tests.conftest import ejecutar_alembic

TABLAS_ESPERADAS = {"tenants", "users"}


def test_el_ciclo_completo_funciona_con_datos_dentro(
    base_migrada: str, url_administradora: str
) -> None:
    asyncio.run(_sembrar(base_migrada))
    assert asyncio.run(_contar(url_administradora, "tenants")) >= len(TENANTS_DE_SEMILLA)

    try:
        ejecutar_alembic(url_administradora, "downgrade", "base")
        tras_downgrade = asyncio.run(_tablas(url_administradora))
    finally:
        # La base de test es compartida y este es el único test que la desmonta.
        # Si `upgrade` no se reintenta pase lo que pase, un fallo aquí hace caer
        # a todos los tests posteriores por un motivo que no es el suyo.
        ejecutar_alembic(url_administradora, "upgrade", "head")

    assert not tras_downgrade & TABLAS_ESPERADAS
    assert asyncio.run(_tablas(url_administradora)).issuperset(TABLAS_ESPERADAS)


def test_las_semillas_traen_al_menos_dos_tenants(
    base_migrada: str, url_administradora: str
) -> None:
    """CA-7: con un solo tenant, una fuga no se nota hasta producción."""
    asyncio.run(_sembrar(base_migrada))

    assert asyncio.run(_contar(url_administradora, "tenants")) >= 2
    assert asyncio.run(_contar(url_administradora, "users")) >= 2


def test_sembrar_dos_veces_no_duplica(base_migrada: str, url_administradora: str) -> None:
    asyncio.run(_sembrar(base_migrada))
    antes = asyncio.run(_contar(url_administradora, "tenants"))

    asyncio.run(_sembrar(base_migrada))

    assert asyncio.run(_contar(url_administradora, "tenants")) == antes


def test_upgrade_deja_la_extension_vector_lista(
    base_migrada: str, url_administradora: str
) -> None:
    """`base_migrada` no se usa en el cuerpo, pero es lo que se está probando.

    Sin pedirla, este test da por hecho que otro la creó antes. En secuencial
    siempre había alguno; al repartir con `pytest-xdist` puede tocarle a un
    worker que no ha migrado nada todavía, y falla por una base que no existe.
    """
    instalada = asyncio.run(
        _escalar(url_administradora, "SELECT 1 FROM pg_extension WHERE extname = 'vector'")
    )

    assert instalada == 1


async def _sembrar(url: str) -> None:
    motor = create_async_engine(url)
    try:
        async with motor.begin() as conexion:
            await sembrar(conexion)
    finally:
        await motor.dispose()


async def _escalar(url: str, consulta: str) -> object:
    motor = create_async_engine(url)
    try:
        async with motor.connect() as conexion:
            return await conexion.scalar(text(consulta))
    finally:
        await motor.dispose()


async def _contar(url: str, tabla: str) -> int:
    # El nombre de la tabla sale de constantes de este módulo, no de entrada externa.
    consulta = f"SELECT count(*) FROM {tabla}"  # noqa: S608
    return int(await _escalar(url, consulta))  # type: ignore[arg-type]


async def _tablas(url: str) -> set[str]:
    motor = create_async_engine(url)
    try:
        async with motor.connect() as conexion:
            filas = await conexion.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = current_schema()")
            )
            return set(filas.scalars().all())
    finally:
        await motor.dispose()
