"""Datos de prueba para los tests que tocan la base.

Insertan por SQL y no por los modelos a propósito: los tests de esquema y de RLS
tienen que poder fallar aunque el mapeo de SQLAlchemy esté mal, no gracias a él.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

_FIJAR_TENANT = text("SELECT set_config('app.tenant_id', :tenant, true)")

_INSERTAR_TENANT = text("INSERT INTO tenants (id, nombre, plan) VALUES (:id, :nombre, :plan)")

# `proveedor_auth = 'local'` exige hash por restricción CHECK: quien entra con
# contraseña tiene que tenerla guardada. Aquí basta con que no sea nulo.
HASH_DE_PRUEBA = "$2b$12$hash.de.prueba.sin.valor.criptografico"

_INSERTAR_USUARIO = text(
    "INSERT INTO users (id, tenant_id, email, password_hash, proveedor_auth) "
    "VALUES (:id, :tenant, :email, :hash, 'local')"
)


@dataclass(frozen=True, slots=True)
class TenantSembrado:
    tenant_id: UUID
    usuario_id: UUID
    email: str


@dataclass(frozen=True, slots=True)
class DosTenants:
    """Lo que necesita un test de fuga: dos tenants con datos propios.

    Se llaman `a` y `b` y no `propio`/`ajeno` porque cuál es cuál depende de lo
    que pruebe cada test.
    """

    a: TenantSembrado
    b: TenantSembrado


async def fijar_tenant(sesion: AsyncSession, tenant_id: UUID) -> None:
    """`set_config(..., true)` es `SET LOCAL`: vive lo que dure la transacción."""
    await sesion.execute(_FIJAR_TENANT, {"tenant": str(tenant_id)})


async def limpiar_tenant(sesion: AsyncSession) -> None:
    await sesion.execute(_FIJAR_TENANT, {"tenant": ""})


async def crear_tenant_con_usuario(
    sesion: AsyncSession, *, nombre: str, plan: str = "free"
) -> TenantSembrado:
    """Con RLS forzado hay que fijar el tenant **antes** de insertarlo."""
    tenant_id = uuid4()
    usuario_id = uuid4()
    email = f"persona@{nombre.lower()}.example"

    await fijar_tenant(sesion, tenant_id)
    await sesion.execute(_INSERTAR_TENANT, {"id": tenant_id, "nombre": nombre, "plan": plan})
    await sesion.execute(
        _INSERTAR_USUARIO,
        {"id": usuario_id, "tenant": tenant_id, "email": email, "hash": HASH_DE_PRUEBA},
    )

    return TenantSembrado(tenant_id=tenant_id, usuario_id=usuario_id, email=email)
