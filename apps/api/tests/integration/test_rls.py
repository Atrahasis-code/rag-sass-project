"""Row Level Security como segunda barrera (US-00-03 · CA-6).

RLS no sustituye al `WHERE tenant_id = …` del repositorio: lo respalda. Si mañana
alguien escribe una consulta a mano y se olvida del filtro, esto es lo que evita
que devuelva datos de otro tenant.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from tests.factorias import crear_tenant_con_usuario, fijar_tenant, limpiar_tenant


async def test_sin_tenant_fijado_no_se_ve_ninguna_fila(sesion: AsyncSession) -> None:
    await crear_tenant_con_usuario(sesion, nombre="Acme")

    await limpiar_tenant(sesion)

    assert await sesion.scalar(text("SELECT count(*) FROM users")) == 0
    assert await sesion.scalar(text("SELECT count(*) FROM tenants")) == 0


async def test_con_un_tenant_fijado_solo_se_ven_sus_filas(sesion: AsyncSession) -> None:
    a = await crear_tenant_con_usuario(sesion, nombre="Acme")
    b = await crear_tenant_con_usuario(sesion, nombre="Globex")

    await fijar_tenant(sesion, a.tenant_id)
    visibles = (await sesion.execute(text("SELECT tenant_id FROM users"))).scalars().all()

    assert set(visibles) == {a.tenant_id}
    assert b.tenant_id not in visibles


async def test_el_tenant_solo_se_ve_a_si_mismo(sesion: AsyncSession) -> None:
    a = await crear_tenant_con_usuario(sesion, nombre="Acme")
    await crear_tenant_con_usuario(sesion, nombre="Globex")

    await fijar_tenant(sesion, a.tenant_id)
    visibles = (await sesion.execute(text("SELECT id FROM tenants"))).scalars().all()

    assert visibles == [a.tenant_id]


async def test_no_se_puede_insertar_una_fila_de_otro_tenant(sesion: AsyncSession) -> None:
    """`WITH CHECK`: con el tenant A fijado, escribir como B se rechaza."""
    a = await crear_tenant_con_usuario(sesion, nombre="Acme")

    await fijar_tenant(sesion, a.tenant_id)
    with pytest.raises(DBAPIError) as fallo:
        await sesion.execute(
            text(
                "INSERT INTO users (id, tenant_id, email, proveedor_auth) "
                "VALUES (:id, :tenant, :email, 'local')"
            ),
            {"id": uuid4(), "tenant": uuid4(), "email": "intruso@example.com"},
        )

    assert "row-level security" in str(fallo.value).lower()


async def test_no_se_puede_mover_una_fila_a_otro_tenant(sesion: AsyncSession) -> None:
    """`WITH CHECK` mira la fila resultante, no la original."""
    a = await crear_tenant_con_usuario(sesion, nombre="Acme")

    await fijar_tenant(sesion, a.tenant_id)
    with pytest.raises(DBAPIError) as fallo:
        await sesion.execute(
            text("UPDATE users SET tenant_id = :ajeno WHERE tenant_id = :propio"),
            {"ajeno": uuid4(), "propio": a.tenant_id},
        )

    assert "row-level security" in str(fallo.value).lower()


async def test_borrar_filas_de_otro_tenant_no_afecta_a_ninguna(sesion: AsyncSession) -> None:
    """Silencioso a propósito: no se distingue «no existe» de «no es tuyo»."""
    a = await crear_tenant_con_usuario(sesion, nombre="Acme")
    b = await crear_tenant_con_usuario(sesion, nombre="Globex")

    await fijar_tenant(sesion, a.tenant_id)
    resultado = await sesion.execute(
        text("DELETE FROM users WHERE id = :ajeno"), {"ajeno": b.usuario_id}
    )

    assert resultado.rowcount == 0


async def test_actualizar_filas_de_otro_tenant_no_afecta_a_ninguna(
    sesion: AsyncSession,
) -> None:
    a = await crear_tenant_con_usuario(sesion, nombre="Acme")
    b = await crear_tenant_con_usuario(sesion, nombre="Globex")

    await fijar_tenant(sesion, a.tenant_id)
    resultado = await sesion.execute(
        text("UPDATE users SET email = 'secuestrado@example.com' WHERE id = :ajeno"),
        {"ajeno": b.usuario_id},
    )

    assert resultado.rowcount == 0
