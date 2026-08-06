"""Semillas de desarrollo: dos tenants con datos propios.

Dos y no uno a propósito (`.claude/docs/data.md`): con un solo tenant, una fuga
entre tenants no se ve en desarrollo — se ve en producción.

    docker compose exec api python -m src.seeds

Los identificadores son deterministas (`uuid5`), así que el script se puede
repetir sin duplicar nada y otras historias pueden referirse a estas filas.
"""

from __future__ import annotations

import asyncio
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

from src.core.config import cargar_settings

ESPACIO_DE_SEMILLAS = uuid5(NAMESPACE_URL, "https://analytics.example/semillas")

# Hash de la contraseña `desarrollo`, calculado con bcrypt. Solo semillas de dev:
# el registro real lo genera US-01-01.
HASH_DE_DESARROLLO = "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewFOTdMbTiRoqQBy"

TENANTS_DE_SEMILLA = (
    {
        "nombre": "Acme Analytics",
        "plan": "free",
        "usuarios": ("ana@acme.example", "bruno@acme.example"),
    },
    {
        "nombre": "Globex Data",
        "plan": "premium",
        "usuarios": ("carla@globex.example",),
    },
)

_FIJAR_TENANT = text("SELECT set_config('app.tenant_id', :tenant, true)")

_INSERTAR_TENANT = text("""
    INSERT INTO tenants (id, nombre, plan)
    VALUES (:id, :nombre, :plan)
    ON CONFLICT (id) DO NOTHING
""")

_INSERTAR_USUARIO = text("""
    INSERT INTO users (id, tenant_id, email, password_hash, proveedor_auth)
    VALUES (:id, :tenant, :email, :hash, 'local')
    ON CONFLICT (id) DO NOTHING
""")


def identificador(*partes: str) -> UUID:
    """Mismo nombre, mismo identificador: el script se puede repetir."""
    return uuid5(ESPACIO_DE_SEMILLAS, "|".join(partes))


async def sembrar(conexion: AsyncConnection) -> None:
    for semilla in TENANTS_DE_SEMILLA:
        nombre = str(semilla["nombre"])
        tenant_id = identificador("tenant", nombre)

        # Con RLS activo hay que fijar el tenant **antes** de insertarlo: la
        # política de escritura compara la fila nueva con `app.tenant_id`.
        await conexion.execute(_FIJAR_TENANT, {"tenant": str(tenant_id)})
        await conexion.execute(
            _INSERTAR_TENANT,
            {"id": tenant_id, "nombre": nombre, "plan": semilla["plan"]},
        )

        for email in semilla["usuarios"]:
            await conexion.execute(
                _INSERTAR_USUARIO,
                {
                    "id": identificador("usuario", email),
                    "tenant": tenant_id,
                    "email": email,
                    "hash": HASH_DE_DESARROLLO,
                },
            )


async def _principal() -> None:
    motor = create_async_engine(cargar_settings().database_url.get_secret_value())
    try:
        async with motor.begin() as conexion:
            await sembrar(conexion)
    finally:
        await motor.dispose()

    nombres = ", ".join(str(semilla["nombre"]) for semilla in TENANTS_DE_SEMILLA)
    print(f"Semillas cargadas: {nombres}")


if __name__ == "__main__":
    asyncio.run(_principal())
