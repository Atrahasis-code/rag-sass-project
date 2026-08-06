"""El tenant: la unidad de aislamiento de toda la plataforma."""

from __future__ import annotations

from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, String
from sqlalchemy.dialects.postgresql import UUID as UUIDdePostgres
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, MarcaDeCreacion


class PlanDeTenant(StrEnum):
    FREE = "free"
    PREMIUM = "premium"


class Tenant(Base, MarcaDeCreacion):
    """Cuenta cliente. Su `id` es el `tenant_id` del resto de tablas.

    El plan vive aquí y no en una tabla aparte para que US-01-06 y US-01-07 lo
    lean sin un join más.
    """

    __tablename__ = "tenants"

    # `String` con CHECK en vez de un ENUM nativo: añadir un plan nuevo es un
    # `ALTER` de la restricción, no un `ALTER TYPE` que arrastra dependencias.
    __table_args__ = (
        CheckConstraint(
            "plan IN ('free', 'premium')",
            name="plan_conocido",
        ),
    )

    id: Mapped[UUID] = mapped_column(UUIDdePostgres(as_uuid=True), primary_key=True, default=uuid4)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    plan: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=PlanDeTenant.FREE.value
    )
