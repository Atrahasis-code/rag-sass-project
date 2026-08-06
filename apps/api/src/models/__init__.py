"""Modelos de SQLAlchemy.

Se reexportan aquí para que Alembic vea todo el metadata con un solo import: un
modelo que no llegue a importarse desaparece de las migraciones sin avisar.
"""

from src.models.base import Base, MarcaDeCreacion
from src.models.tenant import PlanDeTenant, Tenant
from src.models.usuario import ProveedorDeAuth, Usuario

__all__ = [
    "Base",
    "MarcaDeCreacion",
    "PlanDeTenant",
    "ProveedorDeAuth",
    "Tenant",
    "Usuario",
]
