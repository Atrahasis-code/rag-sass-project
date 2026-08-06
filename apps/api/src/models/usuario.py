"""Usuario de un tenant."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as UUIDdePostgres
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, MarcaDeCreacion

LONGITUD_MAXIMA_DE_EMAIL = 320  # RFC 5321: 64 de parte local + @ + 255 de dominio


class ProveedorDeAuth(StrEnum):
    LOCAL = "local"
    GOOGLE = "google"
    GITHUB = "github"


class Usuario(Base, MarcaDeCreacion):
    __tablename__ = "users"

    __table_args__ = (
        # Unicidad **compuesta**: dos tenants distintos pueden tener a la misma
        # persona, y un `UNIQUE (email)` global lo impediría.
        UniqueConstraint("tenant_id", "email"),
        # La primera columna es el tenant: un índice que no empieza por él no
        # sirve para la consulta que de verdad se hace.
        Index("ix_users_tenant_id_creado_en", "tenant_id", "creado_en"),
        CheckConstraint(
            "proveedor_auth IN ('local', 'google', 'github')",
            name="proveedor_conocido",
        ),
        CheckConstraint(
            "proveedor_auth <> 'local' OR password_hash IS NOT NULL",
            name="local_exige_hash",
        ),
    )

    id: Mapped[UUID] = mapped_column(UUIDdePostgres(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(
        UUIDdePostgres(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(String(LONGITUD_MAXIMA_DE_EMAIL), nullable=False)
    # Nulo para quien entra por OAuth: no hay contraseña que guardar.
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    proveedor_auth: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default=ProveedorDeAuth.LOCAL.value
    )
    ultimo_acceso_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
