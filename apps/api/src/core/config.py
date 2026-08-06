"""Configuración leída del entorno.

Mínimo viable para arrancar el entorno de US-00-01. **US-00-02 sustituye esto**
por un modelo de `pydantic-settings` que valida al arranque y falla si falta una
variable requerida (invariante 5 de `CLAUDE.md`).
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    entorno: str
    database_url: str
    redis_url: str


def get_settings() -> Settings:
    """Lee el entorno en el momento de construir la app, no al importar el módulo."""
    return Settings(
        entorno=os.environ.get("APP_ENV", "development"),
        database_url=os.environ.get("DATABASE_URL", ""),
        redis_url=os.environ.get("REDIS_URL", ""),
    )
