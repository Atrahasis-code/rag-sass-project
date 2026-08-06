"""Configuración de la aplicación, validada al arranque.

Invariante 5 de `CLAUDE.md`: los secretos viajan solo por entorno y se validan al
arrancar. Una variable ausente que solo revienta en la ruta que la usaba convierte
un fallo de despliegue en un incidente de producción.

Dos reglas que este módulo sostiene:

- El error de arranque **nombra** la variable y **nunca** imprime su valor.
- Ni el `repr` ni `model_dump()` exponen secretos, porque ambos acaban en un log.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Literal

from pydantic import Field, PostgresDsn, RedisDsn, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.core.logging import ocultar_credenciales

# Longitud mínima de una clave de firma HMAC: por debajo de esto el secreto es
# más corto que la salida del hash y regala margen a un ataque por fuerza bruta.
LONGITUD_MINIMA_DEL_SECRETO = 32

URLS_CON_CREDENCIALES = ("database_url", "redis_url")


class ConfiguracionInvalida(RuntimeError):
    """El entorno no permite arrancar. Su mensaje es apto para un log."""


class Settings(BaseSettings):
    """Configuración efectiva del proceso.

    Cada historia que necesite una variable nueva la añade aquí **y** a
    `.env.example`; un test comprueba que no divergen.
    """

    model_config = SettingsConfigDict(case_sensitive=False, extra="ignore", frozen=True)

    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    database_url: PostgresDsn
    redis_url: RedisDsn

    jwt_secret: SecretStr
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_ttl: int = Field(default=900, gt=0)
    idle_session_ttl: int = Field(default=1800, gt=0)

    # Lista separada por comas, no JSON: se escribe a mano en un `.env`.
    cors_origins: str = "http://localhost:3000"

    @field_validator("jwt_secret")
    @classmethod
    def _suficientemente_largo(cls, valor: SecretStr) -> SecretStr:
        # Validador propio en vez de `Field(min_length=...)`: el mensaje de
        # Pydantic habla de «items», y quien lea este error a las tres de la
        # mañana necesita que hable de caracteres.
        if len(valor.get_secret_value()) < LONGITUD_MINIMA_DEL_SECRETO:
            raise ValueError(f"debe tener al menos {LONGITUD_MINIMA_DEL_SECRETO} caracteres")
        return valor

    @field_validator("cors_origins")
    @classmethod
    def _rechaza_el_comodin(cls, valor: str) -> str:
        origenes = _separar(valor)
        if not origenes:
            raise ValueError("debe declarar al menos un origen")
        if "*" in origenes:
            raise ValueError(
                "el comodín '*' no se admite: la API responde con credenciales y "
                "eso dejaría a cualquier página leer respuestas autenticadas"
            )
        return valor

    @property
    def origenes_cors(self) -> list[str]:
        return _separar(self.cors_origins)

    def model_dump(self, **kwargs: Any) -> dict[str, Any]:
        """Volcado seguro para logs: las URLs pierden la contraseña."""
        datos = super().model_dump(**kwargs)
        for campo in URLS_CON_CREDENCIALES:
            if campo in datos:
                datos[campo] = ocultar_credenciales(str(datos[campo]))
        return datos

    def __repr_args__(self) -> Iterable[tuple[str | None, Any]]:
        for nombre, valor in super().__repr_args__():
            if nombre in URLS_CON_CREDENCIALES:
                yield nombre, ocultar_credenciales(str(valor))
            else:
                yield nombre, valor


def _separar(valor: str) -> list[str]:
    return [pieza.strip() for pieza in valor.split(",") if pieza.strip()]


def cargar_settings() -> Settings:
    """Lee y valida el entorno. Falla con un mensaje accionable y sin secretos."""
    try:
        return Settings()
    except ValidationError as fallo:
        # `from None` a propósito: la excepción de Pydantic lleva el valor recibido
        # en cada error, y encadenarla lo imprimiría en el traceback.
        raise ConfiguracionInvalida(_describir(fallo)) from None


def _describir(fallo: ValidationError) -> str:
    """Construye el mensaje solo con el nombre del campo y la razón, nunca el valor."""
    lineas = ["Configuración inválida. Revisa las variables de entorno:"]
    for detalle in fallo.errors():
        variable = ".".join(str(parte) for parte in detalle["loc"]).upper()
        lineas.append(f"  · {variable}: {detalle['msg']}")
    lineas.append("Referencia de variables: .env.example")
    return "\n".join(lineas)
