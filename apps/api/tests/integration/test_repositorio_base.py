"""Fuga entre tenants en el repositorio base (US-00-03).

El test más caro de omitir del proyecto: si el filtro por tenant se puede saltar,
todo lo demás da igual. Se prueba contra Postgres real, con dos tenants sembrados.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Usuario
from src.repositories.base import LIMITE_MAXIMO, RepositorioBase
from tests.factorias import crear_tenant_con_usuario


class RepositorioDeUsuarios(RepositorioBase[Usuario]):
    modelo = Usuario


async def test_no_devuelve_filas_de_otro_tenant(sesion: AsyncSession) -> None:
    a = await crear_tenant_con_usuario(sesion, nombre="Acme")
    b = await crear_tenant_con_usuario(sesion, nombre="Globex")

    usuarios = await RepositorioDeUsuarios(sesion, a.tenant_id).listar()

    identificadores = {usuario.id for usuario in usuarios}
    assert identificadores == {a.usuario_id}
    assert b.usuario_id not in identificadores


async def test_obtener_por_id_ajeno_devuelve_nada(sesion: AsyncSession) -> None:
    """Conocer el identificador de otro tenant no da acceso a la fila."""
    a = await crear_tenant_con_usuario(sesion, nombre="Acme")
    b = await crear_tenant_con_usuario(sesion, nombre="Globex")

    encontrado = await RepositorioDeUsuarios(sesion, a.tenant_id).obtener(b.usuario_id)

    assert encontrado is None


async def test_obtener_por_id_propio_devuelve_la_fila(sesion: AsyncSession) -> None:
    a = await crear_tenant_con_usuario(sesion, nombre="Acme")

    encontrado = await RepositorioDeUsuarios(sesion, a.tenant_id).obtener(a.usuario_id)

    assert encontrado is not None
    assert encontrado.email == a.email


async def test_un_tenant_inexistente_no_ve_nada(sesion: AsyncSession) -> None:
    await crear_tenant_con_usuario(sesion, nombre="Acme")

    usuarios = await RepositorioDeUsuarios(sesion, uuid4()).listar()

    assert usuarios == []


async def test_el_limite_esta_acotado(sesion: AsyncSession) -> None:
    """Toda consulta de colección lleva `LIMIT`, y el que pide el llamante tiene tope."""
    a = await crear_tenant_con_usuario(sesion, nombre="Acme")
    repositorio = RepositorioDeUsuarios(sesion, a.tenant_id)

    with pytest.raises(ValueError, match="límite"):
        await repositorio.listar(limite=LIMITE_MAXIMO + 1)

    with pytest.raises(ValueError, match="límite"):
        await repositorio.listar(limite=0)


async def test_el_repositorio_deja_el_tenant_fijado_para_rls(sesion: AsyncSession) -> None:
    """La barrera de RLS depende de que alguien fije `app.tenant_id`: lo hace el repositorio."""
    from sqlalchemy import text

    a = await crear_tenant_con_usuario(sesion, nombre="Acme")
    await sesion.execute(text("SELECT set_config('app.tenant_id', '', true)"))

    await RepositorioDeUsuarios(sesion, a.tenant_id).listar()

    fijado = await sesion.scalar(text("SELECT current_setting('app.tenant_id', true)"))
    assert fijado == str(a.tenant_id)
