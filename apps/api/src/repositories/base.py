"""Repositorio base: el único sitio donde se filtra por tenant.

Invariante 1 de `CLAUDE.md`. La regla de `.claude/docs/data.md` es explícita: el
filtro se aplica **en un sitio**, no repetido a mano en cada método, y un método
que acepta `tenant_id` opcional es un bug esperando a que alguien tenga prisa.

Dos barreras, no una:

1. El `WHERE tenant_id = …` que añade `_consulta_base`.
2. `app.tenant_id`, que este repositorio fija en la sesión y del que dependen las
   políticas de RLS de la base. Si alguien escribe SQL a mano y se olvida del
   filtro, la segunda barrera lo sostiene.
"""

from __future__ import annotations

from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import Select, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from src.models.base import Base

LIMITE_POR_DEFECTO = 50
LIMITE_MAXIMO = 200

_FIJAR_TENANT = text("SELECT set_config('app.tenant_id', :tenant, true)")


class RepositorioBase[M: Base]:
    """Acceso a datos de **un** tenant. El tenant se fija al construirlo."""

    modelo: ClassVar[type[Any]]

    # `Tenant` es el único modelo que se identifica por su propio `id`. Se declara
    # a mano y no se deduce: deducirlo hacía que un modelo al que se le olvidó el
    # `tenant_id` filtrara por `id` y devolviera siempre cero filas, escondiendo
    # el error de modelado detrás de un resultado vacío perfectamente plausible.
    el_id_es_el_tenant: ClassVar[bool] = False

    def __init__(self, sesion: AsyncSession, tenant_id: UUID) -> None:
        if getattr(type(self), "modelo", None) is None:
            raise NotImplementedError(f"{type(self).__name__} debe declarar `modelo`")
        if not tenant_id:
            raise ValueError("el tenant_id es obligatorio: sin él la consulta no está acotada")

        self.columna_tenant()  # falla aquí y no en la primera consulta

        self._sesion = sesion
        self._tenant_id = tenant_id

    @property
    def tenant_id(self) -> UUID:
        return self._tenant_id

    @classmethod
    def columna_tenant(cls) -> InstrumentedAttribute[UUID]:
        """La columna por la que se acota **todo** lo que hace este repositorio."""
        if cls.el_id_es_el_tenant:
            return cls.modelo.id

        # Nada de `or`: evaluar un booleano sobre una columna de SQLAlchemy lanza.
        columna = getattr(cls.modelo, "tenant_id", None)
        if columna is None:
            raise NotImplementedError(
                f"{cls.modelo.__name__} no tiene `tenant_id`. Si el modelo *es* el "
                f"tenant, declara `el_id_es_el_tenant = True` en el repositorio."
            )
        return columna

    async def listar(self, *, limite: int = LIMITE_POR_DEFECTO) -> list[M]:
        """Colección **siempre** acotada: en analítica una tabla crece rápido."""
        _validar_limite(limite)
        await self._preparar_sesion()

        filas = await self._sesion.execute(self._consulta_base().limit(limite))
        return list(filas.scalars().all())

    async def obtener(self, id_: UUID) -> M | None:
        """Conocer el identificador de otro tenant no da acceso a su fila."""
        await self._preparar_sesion()

        filas = await self._sesion.execute(
            self._consulta_base().where(self.modelo.id == id_).limit(1)
        )
        return filas.scalar_one_or_none()

    async def agregar(self, instancia: M) -> M:
        """Fija el tenant en la instancia: no se acepta el que traiga puesto."""
        await self._preparar_sesion()

        setattr(instancia, self.columna_tenant().key, self._tenant_id)
        self._sesion.add(instancia)
        await self._sesion.flush()
        return instancia

    def _consulta_base(self) -> Select[tuple[M]]:
        return select(self.modelo).where(self.columna_tenant() == self._tenant_id)

    async def _preparar_sesion(self) -> None:
        """`set_config(..., true)` es `SET LOCAL`: dura lo que la transacción."""
        await self._sesion.execute(_FIJAR_TENANT, {"tenant": str(self._tenant_id)})


def _validar_limite(limite: int) -> None:
    if limite < 1 or limite > LIMITE_MAXIMO:
        raise ValueError(f"el límite debe estar entre 1 y {LIMITE_MAXIMO}, no {limite}")
