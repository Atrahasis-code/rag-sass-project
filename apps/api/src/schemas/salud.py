"""Contenido de `/health`. Va en `data`, dentro del sobre uniforme."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

EstadoDeChequeo = Literal["ok", "down"]
EstadoGeneral = Literal["ok", "degraded"]


class Chequeos(BaseModel):
    """Estado de cada dependencia, una por campo."""

    database: EstadoDeChequeo
    redis: EstadoDeChequeo


class EstadoDeSalud(BaseModel):
    """`degraded` mientras el proceso vive pero algo de lo que usa no responde."""

    status: EstadoGeneral
    checks: Chequeos
