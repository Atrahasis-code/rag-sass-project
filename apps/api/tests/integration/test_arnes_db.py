"""Humo del arnés contra la base (US-00-05 · CA-2, CA-3, CA-9).

Aislamiento por transacción: cada test escribe lo que necesita y la base vuelve
sola a su estado anterior. Recrearla entre tests costaría segundos por test y
acabaría con nadie ejecutándolos.
"""

from __future__ import annotations

import os

from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from tests.conftest import NOMBRE_BASE_DE_TEST
from tests.factorias import DosTenants, crear_tenant_con_usuario, fijar_tenant

NOMBRE_DEL_TENANT_DE_HUMO = "Arnes"


async def test_lo_que_escribe_un_test_no_sobrevive_a_su_rollback(
    base_migrada: str, url_administradora: str
) -> None:
    """CA-2: rollback al terminar, sin recrear la base entre tests.

    Escritura y comprobación van en un mismo test, y no en dos «en pareja» que
    se pasen el testigo por orden de definición. Dos tests encadenados dan por
    hecho que corren en el mismo proceso, y `pytest-xdist` reparte por defecto
    con `--dist=load`: al segundo puede tocarle un worker con **otra** base,
    donde la fila nunca estuvo. La ausencia se cumpliría sola y el test pasaría
    en verde sin haber ejercitado el rollback.

    La comprobación final la firma el rol administrador y no el de la
    aplicación. Con RLS forzado y sin tenant fijado, la política deja al rol de
    la aplicación sin ver una sola fila: su `count(*) == 0` no distingue un
    rollback que funcionó de uno que no ocurrió.
    """
    motor = create_async_engine(base_migrada)
    try:
        async with motor.connect() as conexion:
            transaccion = await conexion.begin()
            fabrica = async_sessionmaker(bind=conexion, expire_on_commit=False)
            async with fabrica() as sesion:
                await crear_tenant_con_usuario(sesion, nombre=NOMBRE_DEL_TENANT_DE_HUMO)
                escritos = await sesion.scalar(text("SELECT count(*) FROM users"))
            await transaccion.rollback()
    finally:
        await motor.dispose()

    assert escritos == 1, "sin escritura previa, la ausencia de después no prueba nada"
    assert await _contar_tenants_de_humo(url_administradora) == 0


async def test_la_fixture_de_dos_tenants_deja_datos_separados(
    sesion: AsyncSession, dos_tenants: DosTenants
) -> None:
    """CA-9: la base de todo test de fuga, ya montada."""
    await fijar_tenant(sesion, dos_tenants.a.tenant_id)
    de_a = (await sesion.execute(text("SELECT tenant_id FROM users"))).scalars().all()

    await fijar_tenant(sesion, dos_tenants.b.tenant_id)
    de_b = (await sesion.execute(text("SELECT tenant_id FROM users"))).scalars().all()

    assert set(de_a) == {dos_tenants.a.tenant_id}
    assert set(de_b) == {dos_tenants.b.tenant_id}
    assert dos_tenants.a.tenant_id != dos_tenants.b.tenant_id


async def test_cada_worker_trabaja_sobre_su_propia_base(base_migrada: str) -> None:
    """CA-3: con `pytest-xdist` dos workers no pueden compartir base.

    Comparten cluster y comparten rol; lo que no pueden compartir son las filas,
    o el rollback de uno tumba lo que otro está leyendo.
    """
    worker = os.environ.get("PYTEST_XDIST_WORKER")
    nombre = make_url(base_migrada).database

    if worker is None:
        assert nombre == NOMBRE_BASE_DE_TEST
    else:
        assert nombre == f"{NOMBRE_BASE_DE_TEST}_{worker}"


async def _contar_tenants_de_humo(url_administradora: str) -> int:
    motor = create_async_engine(url_administradora)
    try:
        async with motor.connect() as conexion:
            huellas = await conexion.scalar(
                text("SELECT count(*) FROM tenants WHERE nombre = :nombre"),
                {"nombre": NOMBRE_DEL_TENANT_DE_HUMO},
            )
            return int(huellas)  # type: ignore[arg-type]
    finally:
        await motor.dispose()
