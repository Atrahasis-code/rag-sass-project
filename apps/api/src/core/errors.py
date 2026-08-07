"""Excepciones de dominio y el código HTTP que le corresponde a cada una.

El router no captura ninguna de estas: las lanza el servicio o el repositorio y
las traduce el manejador central (`src/core/manejadores.py`). Añadir un caso
nuevo es añadir una subclase, no un `try` en un endpoint.

**403 o 404 en un acceso cruzado entre tenants.** La regla del proyecto es que un
tenant que pide un recurso de otro nunca recibe datos; aquí se cierra cuál de los
dos códigos se usa:

- `NotFoundError` (404) cuando el recurso no es visible para el tenant. Es el
  caso normal, porque un 403 confirmaría que el identificador existe y eso ya es
  información de otro tenant.
- `PermissionDeniedError` (403) solo cuando el recurso **sí** es suyo y lo que
  falla es la acción: un rol sin permiso, un plan que no la incluye.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar

from src.schemas.common import CampoInvalido


class DomainError(Exception):
    """Base de los fallos previstos. El mensaje se le enseña a quien llama.

    Todo lo que herede de aquí es un fallo que la aplicación sabe explicar. Lo
    que no lo sea acaba en el manejador de excepciones inesperadas, que responde
    un 500 genérico y deja el detalle en el log.
    """

    estado_http: ClassVar[int] = 500
    codigo: ClassVar[str] = "error_de_dominio"

    def __init__(self, mensaje: str, *, campos: Sequence[CampoInvalido] = ()) -> None:
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.campos: tuple[CampoInvalido, ...] = tuple(campos)


class NotFoundError(DomainError):
    """El recurso no existe o no es visible para este tenant."""

    estado_http: ClassVar[int] = 404
    codigo: ClassVar[str] = "no_encontrado"


class PermissionDeniedError(DomainError):
    """El recurso es suyo, pero la acción no le está permitida."""

    estado_http: ClassVar[int] = 403
    codigo: ClassVar[str] = "acceso_denegado"


class ValidationError(DomainError):
    """Entrada inválida por una regla de negocio, no por su tipo.

    El nombre choca a propósito con el de Pydantic: lo que valida el esquema se
    convierte en 422 solo; esto es para lo que hay que comprobar contra datos
    —un rango de fechas al revés, un plan que no admite la operación—. Se importa
    con nombre calificado (`errors.ValidationError`) donde convivan las dos.
    """

    estado_http: ClassVar[int] = 422
    codigo: ClassVar[str] = "entrada_invalida"


class QuotaExceededError(DomainError):
    """El tenant agotó el límite de su plan."""

    estado_http: ClassVar[int] = 429
    codigo: ClassVar[str] = "cuota_superada"


class UpstreamError(DomainError):
    """Un servicio del que dependemos falló o no respondió a tiempo.

    El mensaje describe **nuestro** servicio, nunca lo que devolvió el proveedor:
    sus errores traen a veces claves de API y trozos del cuerpo enviado.
    """

    estado_http: ClassVar[int] = 502
    codigo: ClassVar[str] = "servicio_externo"
