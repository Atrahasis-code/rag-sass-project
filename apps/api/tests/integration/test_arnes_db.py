"""Humo del arnés contra la base (US-00-05 · CA-2, CA-3, CA-9).

Aislamiento por transacción: cada test escribe lo que necesita y la base vuelve
sola a su estado anterior. Recrearla entre tests costaría segundos por test y
acabaría con nadie ejecutándolos.
"""

from __future__ import annotations

import os

from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import NOMBRE_BASE_DE_TEST
from tests.factorias import DosTenants, crear_tenant_con_usuario, fijar_tenant, limpiar_tenant

NOMBRE_DEL_TENANT_DE_HUMO = "Arnes"


# Los dos tests de abajo van en pareja y en este orden: pytest los ejecuta según
# su orden de definición, y el segundo comprueba lo que el primero deshizo.


async def test_un_test_puede_escribir_en_la_base(sesion: AsyncSession) -> None:
    sembrado = await crear_tenant_con_usuario(sesion, nombre=NOMBRE_DEL_TENANT_DE_HUMO)
    await fijar_tenant(sesion, sembrado.tenant_id)

    assert await sesion.scalar(text("SELECT count(*) FROM users")) == 1


async def test_lo_que_escribio_el_test_anterior_ya_no_esta(sesion: AsyncSession) -> None:
    """CA-2: rollback al terminar, sin recrear la base entre tests."""
    await limpiar_tenant(sesion)

    huellas = await sesion.scalar(
        text("SELECT count(*) FROM tenants WHERE nombre = :nombre"),
        {"nombre": NOMBRE_DEL_TENANT_DE_HUMO},
    )
    assert huellas == 0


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
