"""El esquema aplicado cumple las reglas de tenancy (US-00-03 · CA-3, CA-4, CA-5).

Se interroga a Postgres, no a los modelos de SQLAlchemy: lo que importa es lo que
acabó en la base, que es lo que protege los datos cuando alguien escribe SQL a mano.
"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

COLUMNA_DE_TENANT = "tenant_id"
TABLAS_DE_NEGOCIO = ("users",)


async def test_la_extension_vector_esta_habilitada(sesion: AsyncSession) -> None:
    instalada = await sesion.scalar(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'"))

    assert instalada == 1


async def test_tenant_id_es_obligatorio_y_apunta_a_tenants(sesion: AsyncSession) -> None:
    nulable = await sesion.scalar(
        text(
            "SELECT is_nullable FROM information_schema.columns "
            "WHERE table_name = 'users' AND column_name = 'tenant_id'"
        )
    )
    referencia = await sesion.scalar(
        text(
            "SELECT confrelid::regclass::text FROM pg_constraint "
            "WHERE conrelid = 'users'::regclass AND contype = 'f'"
        )
    )

    assert nulable == "NO"
    assert referencia == "tenants"


async def test_toda_unicidad_de_negocio_es_compuesta_con_el_tenant(
    sesion: AsyncSession,
) -> None:
    """Un `UNIQUE (email)` global impediría que dos tenants tengan el mismo usuario."""
    for tabla in TABLAS_DE_NEGOCIO:
        restricciones = (await sesion.execute(_COLUMNAS_UNICAS, {"tabla": tabla})).all()

        assert restricciones, f"{tabla} no declara ninguna unicidad de negocio"
        for nombre, columnas in restricciones:
            assert COLUMNA_DE_TENANT in columnas, f"{nombre} es global: {columnas}"


async def test_los_indices_empiezan_por_el_tenant(sesion: AsyncSession) -> None:
    """Si el tenant no va primero, el índice no sirve para la consulta que importa."""
    for tabla in TABLAS_DE_NEGOCIO:
        indices = (await sesion.execute(_PRIMERA_COLUMNA_DE_INDICE, {"tabla": tabla})).all()

        assert indices, f"{tabla} no tiene índices de consulta"
        for nombre, primera in indices:
            assert primera == COLUMNA_DE_TENANT, f"{nombre} empieza por {primera}"


async def test_el_usuario_se_borra_con_su_tenant(sesion: AsyncSession) -> None:
    """Sin cascada, borrar un tenant deja usuarios huérfanos o falla."""
    # `confdeltype` es de tipo "char": sin el cast llega como bytes.
    regla = await sesion.scalar(
        text(
            "SELECT confdeltype::text FROM pg_constraint "
            "WHERE conrelid = 'users'::regclass AND contype = 'f'"
        )
    )

    assert regla == "c"


_COLUMNAS_UNICAS = text("""
    SELECT c.conname,
           array_agg(a.attname ORDER BY k.ord) AS columnas
      FROM pg_constraint c
      JOIN LATERAL unnest(c.conkey) WITH ORDINALITY AS k(attnum, ord) ON TRUE
      JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = k.attnum
     WHERE c.conrelid = CAST(:tabla AS regclass)
       AND c.contype = 'u'
     GROUP BY c.oid, c.conname
""")

_PRIMERA_COLUMNA_DE_INDICE = text("""
    SELECT i.relname,
           a.attname
      FROM pg_index x
      JOIN pg_class i ON i.oid = x.indexrelid
      JOIN pg_class t ON t.oid = x.indrelid
      JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = x.indkey[0]
     WHERE t.relname = :tabla
       AND NOT x.indisprimary
""")
