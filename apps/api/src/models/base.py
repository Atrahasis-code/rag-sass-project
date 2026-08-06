"""Clase base de los modelos y convención de nombres.

La convención importa para las migraciones: sin ella, Postgres inventa el nombre
de cada índice y restricción, y un `downgrade` que quiere soltarlos por nombre no
encuentra lo que busca.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

CONVENCION_DE_NOMBRES = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCION_DE_NOMBRES)


class MarcaDeCreacion:
    """Mixin: cuándo apareció la fila, con hora del servidor.

    `server_default` y no un valor de Python: la hora la pone la base, que es la
    única que ven todos los procesos por igual.
    """

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
