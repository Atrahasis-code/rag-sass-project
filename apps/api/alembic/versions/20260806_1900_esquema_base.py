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
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_esquema_base"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ROL_POR_DEFECTO = "analytics_app"
LONGITUD_MAXIMA_DE_ROL = 63  # NAMEDATALEN - 1, el límite de un identificador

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
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f'REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM "{rol}"'
    )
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
    # patrón va con CREATE INDEX CONCURRENTLY, que **no** puede correr dentro de
    # una transacción: esa migración tendrá que envolverlo en
    # `with op.get_context().autocommit_block():`, porque `env.py` envuelve cada
    # migración en una transacción.
    op.create_index("ix_users_tenant_id_creado_en", "users", ["tenant_id", "creado_en"])


def _crear_funcion_de_tenant() -> None:
    """`NULLIF` para que una cadena vacía sea «sin tenant» y no un error de casteo.

    `search_path` fijado: es la función de la que cuelga todo el aislamiento, y
    así ninguna edición futura puede resolver un nombre sin cualificar contra un
    esquema que controle otro.
    """
    op.execute("""
        CREATE OR REPLACE FUNCTION tenant_actual() RETURNS uuid
        LANGUAGE sql
        STABLE
        SET search_path = pg_catalog, pg_temp
        AS $$
            SELECT NULLIF(current_setting('app.tenant_id', true), '')::uuid
        $$
    """)


def _activar_rls() -> None:
    """Segunda barrera. La primera sigue siendo el `WHERE` del repositorio.

    Sin tenant fijado, `tenant_actual()` es NULL y la comparación no devuelve
    ninguna fila: por omisión no se ve nada, que es la postura correcta.
    """
    # Los nombres salen de `TABLAS_CON_TENANT`, constantes de este módulo: nunca
    # de datos de tenant ni de entrada externa. Van entrecomillados igualmente,
    # porque este es el patrón que copiarán las migraciones de E03 y E04.
    for tabla, columna in TABLAS_CON_TENANT:
        op.execute(f'ALTER TABLE "{tabla}" ENABLE ROW LEVEL SECURITY')
        # FORCE cubre el caso de que el dueño de la tabla deje de ser superusuario.
        op.execute(f'ALTER TABLE "{tabla}" FORCE ROW LEVEL SECURITY')
        op.execute(f"""
            CREATE POLICY "{POLITICA}" ON "{tabla}"
            USING ("{columna}" = tenant_actual())
            WITH CHECK ("{columna}" = tenant_actual())
        """)


def _conceder_permisos(rol: str) -> None:
    # `PUBLIC` conserva USAGE sobre `public` por omisión: cualquier rol nuevo del
    # cluster lo heredaría sin que nadie lo haya decidido.
    op.execute("REVOKE ALL ON SCHEMA public FROM PUBLIC")

    op.execute(f'GRANT USAGE ON SCHEMA public TO "{rol}"')
    op.execute(f'GRANT SELECT, INSERT, UPDATE, DELETE ON tenants, users TO "{rol}"')

    # Sin esto, cada tabla nueva de E03/E04/E06 nacería sin permisos para la API:
    # existiría, tendría RLS, y la aplicación no podría ni leerla. `ALTER DEFAULT
    # PRIVILEGES` no es retroactivo, de ahí que el GRANT de arriba siga haciendo falta.
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "{rol}"'
    )


def _rol_de_aplicacion() -> str:
    """Comprobación de cordura, no de seguridad: el entrecomillado lo hace `%I`.

    Antes esto exigía `[a-z_][a-z0-9_]*`, más estricto que lo que acepta el script
    de inicialización de `db`. Un `APP_DB_USER` con mayúsculas dejaba el volumen
    bien inicializado y luego reventaba **todos** los `alembic upgrade head`.
    """
    rol = os.environ.get("APP_DB_USER", ROL_POR_DEFECTO).strip()
    if not rol or len(rol) > LONGITUD_MAXIMA_DE_ROL:
        raise ValueError(f"APP_DB_USER debe tener entre 1 y {LONGITUD_MAXIMA_DE_ROL} caracteres")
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
    """Crea el rol, y si otro proceso se adelantó, calla.

    **Nada de `IF NOT EXISTS` seguido de `CREATE ROLE`.** Ese patrón es un
    check-then-act: con dos `alembic upgrade head` a la vez —dos réplicas
    arrancando, un despliegue rolling— los dos pasan la comprobación y uno falla.
    Postgres registra en su log el statement que provocó el error, así que la
    contraseña del rol acabaría en texto plano en el log del servidor, que
    normalmente se recolecta hacia un agregador central.

    Capturando el error dentro del bloque, nunca sale de PL/pgSQL y no hay
    statement que registrar. Se capturan dos códigos porque Postgres no siempre
    da el mismo: dos `CREATE ROLE` verdaderamente simultáneos chocan en el índice
    único de `pg_authid` y eso llega como `unique_violation`, no como
    `duplicate_object`. Con `pytest-xdist` esa carrera deja de ser teórica.

    `format` con `%I` y `%L` deja el entrecomillado en manos de Postgres; los
    literales que llegan hasta ahí se escapan doblando la comilla simple.
    """
    return f"""
        DO $$
        BEGIN
            EXECUTE format(
                'CREATE ROLE %I LOGIN PASSWORD %L '
                'NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS',
                '{_literal(rol)}', '{_literal(clave)}'
            );
        EXCEPTION WHEN duplicate_object OR unique_violation THEN
            NULL;  -- otra migración concurrente se adelantó
        END
        $$
    """


def _literal(valor: str) -> str:
    return valor.replace("'", "''")
