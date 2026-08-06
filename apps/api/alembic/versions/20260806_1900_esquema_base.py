"""Esquema base multi-tenant: extensión vector, tenants, users y RLS.

Revision ID: 0001_esquema_base
Revises:
Create Date: 2026-08-06

La tabla de chunks con su columna `vector(N)` **no** se crea aquí: su dimensión
depende del modelo de embeddings, que todavía no está elegido (US-04-04).

Esta migración crea también el **rol de aplicación**. Es cluster-wide y por tanto
impropio de una migración de esquema, pero la alternativa —un script de
inicialización de Postgres— solo corre en un volumen recién creado, y dejaría
`alembic upgrade head` sin poder levantar el esquema sobre una base existente.
El rol es imprescindible aquí y no cosmético: **RLS no se aplica a un
superusuario**, así que si la API se conectara con el rol que crea la imagen de
Postgres, las políticas de abajo no protegerían nada.
"""

from __future__ import annotations

import os
import re
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_esquema_base"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ROL_POR_DEFECTO = "analytics_app"
NOMBRE_DE_ROL_VALIDO = re.compile(r"[a-z_][a-z0-9_]{0,62}")

TABLAS_CON_TENANT = (("tenants", "id"), ("users", "tenant_id"))
POLITICA = "aislamiento_por_tenant"


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    rol = _rol_de_aplicacion()
    op.execute(_sentencia_de_rol(rol, _clave_de_aplicacion()))

    _crear_tablas()
    _crear_funcion_de_tenant()
    _activar_rls()
    _conceder_permisos(rol)


def downgrade() -> None:
    rol = _rol_de_aplicacion()

    for tabla, _ in TABLAS_CON_TENANT:
        op.execute(f"DROP POLICY IF EXISTS {POLITICA} ON {tabla}")

    op.drop_index("ix_users_tenant_id_creado_en", table_name="users")
    op.drop_table("users")
    op.drop_table("tenants")

    op.execute("DROP FUNCTION IF EXISTS tenant_actual()")
    op.execute(f'REVOKE USAGE ON SCHEMA public FROM "{rol}"')
    op.execute("DROP EXTENSION IF EXISTS vector")
    # El rol no se borra: es del cluster y puede estar en uso por otra base.


def _crear_tablas() -> None:
    op.create_table(
        "tenants",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("plan", sa.String(length=20), server_default="free", nullable=False),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_tenants"),
        # Sin prefijo `ck_tenants_`: la convención de nombres de `Base.metadata`
        # lo añade ella. Escribirlo aquí lo duplicaría —`ck_tenants_ck_tenants_…`—
        # y los modelos dejarían de coincidir con la base.
        sa.CheckConstraint("plan IN ('free', 'premium')", name="plan_conocido"),
    )

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=True),
        sa.Column("proveedor_auth", sa.String(length=30), server_default="local", nullable=False),
        sa.Column("ultimo_acceso_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name="fk_users_tenant_id_tenants",
            ondelete="CASCADE",
        ),
        # Compuesta con el tenant: dos clientes pueden tener a la misma persona.
        sa.UniqueConstraint("tenant_id", "email", name="uq_users_tenant_id_email"),
        sa.CheckConstraint(
            "proveedor_auth IN ('local', 'google', 'github')",
            name="proveedor_conocido",
        ),
        sa.CheckConstraint(
            "proveedor_auth <> 'local' OR password_hash IS NOT NULL",
            name="local_exige_hash",
        ),
    )

    # La primera columna es el tenant. En E04, sobre tablas grandes, este mismo
    # patrón va con CREATE INDEX CONCURRENTLY y fuera de transacción.
    op.create_index("ix_users_tenant_id_creado_en", "users", ["tenant_id", "creado_en"])


def _crear_funcion_de_tenant() -> None:
    """`NULLIF` para que una cadena vacía sea «sin tenant» y no un error de casteo."""
    op.execute("""
        CREATE OR REPLACE FUNCTION tenant_actual() RETURNS uuid
        LANGUAGE sql
        STABLE
        AS $$
            SELECT NULLIF(current_setting('app.tenant_id', true), '')::uuid
        $$
    """)


def _activar_rls() -> None:
    """Segunda barrera. La primera sigue siendo el `WHERE` del repositorio.

    Sin tenant fijado, `tenant_actual()` es NULL y la comparación no devuelve
    ninguna fila: por omisión no se ve nada, que es la postura correcta.
    """
    for tabla, columna in TABLAS_CON_TENANT:
        op.execute(f"ALTER TABLE {tabla} ENABLE ROW LEVEL SECURITY")
        # FORCE cubre el caso de que el dueño de la tabla deje de ser superusuario.
        op.execute(f"ALTER TABLE {tabla} FORCE ROW LEVEL SECURITY")
        op.execute(f"""
            CREATE POLICY {POLITICA} ON {tabla}
            USING ({columna} = tenant_actual())
            WITH CHECK ({columna} = tenant_actual())
        """)


def _conceder_permisos(rol: str) -> None:
    op.execute(f'GRANT USAGE ON SCHEMA public TO "{rol}"')
    op.execute(f'GRANT SELECT, INSERT, UPDATE, DELETE ON tenants, users TO "{rol}"')


def _rol_de_aplicacion() -> str:
    rol = os.environ.get("APP_DB_USER", ROL_POR_DEFECTO)
    if not NOMBRE_DE_ROL_VALIDO.fullmatch(rol):
        raise ValueError(f"APP_DB_USER no es un nombre de rol admisible: {rol!r}")
    return rol


def _clave_de_aplicacion() -> str:
    try:
        return os.environ["APP_DB_PASSWORD"]
    except KeyError:
        raise RuntimeError(
            "falta APP_DB_PASSWORD: es la contraseña del rol con el que se conecta "
            "la API. Ver .env.example"
        ) from None


def _sentencia_de_rol(rol: str, clave: str) -> str:
    """`CREATE ROLE` no admite parámetros, así que el literal se escapa a mano.

    El nombre del rol ya pasó por `NOMBRE_DE_ROL_VALIDO`; la contraseña se escapa
    doblando las comillas simples, que es lo que espera Postgres.
    """
    literal = clave.replace("'", "''")
    return f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{rol}') THEN
                CREATE ROLE {rol} LOGIN PASSWORD '{literal}'
                    NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
            END IF;
        END
        $$
    """  # noqa: S608 — sin interpolación de datos de usuario: rol validado, clave escapada
