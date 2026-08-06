"""Configuración de la aplicación, validada al arranque.

Invariante 5 de `CLAUDE.md`: los secretos viajan solo por entorno y se validan al
arrancar. Una variable ausente que solo revienta en la ruta que la usaba convierte
un fallo de despliegue en un incidente de producción.

Dos reglas que este módulo sostiene:

- El error de arranque **nombra** la variable y **nunca** imprime su valor.
- Ningún camino de serialización expone un secreto. Eso lo garantiza el **tipo**
  (`SecretStr`), no un método sobrescrito: `model_dump_json()`, `dict(settings)` y
  la iteración del modelo no pasan por `model_dump()`, así que protegerlos ahí
  dejaba tres agujeros abiertos.

Las URLs de conexión son secretos: llevan la contraseña dentro. Para diagnosticar
sin destaparlas están `database_url_redactada` y `redis_url_redactada`.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import (
    Field,
    PostgresDsn,
    RedisDsn,
    SecretStr,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.core.logging import ocultar_credenciales

# Longitud mínima de una clave de firma HMAC: por debajo de esto el secreto es
# más corto que la salida del hash y regala margen a un ataque por fuerza bruta.
LONGITUD_MINIMA_DEL_SECRETO = 32

# Caracteres distintos mínimos para no dar por bueno un `aaaa…` de relleno.
VARIEDAD_MINIMA_DEL_SECRETO = 8

# El relleno que trae `.env.example`. En producción no puede pasar por secreto:
# está en el historial público del repositorio.
SECRETO_DE_EJEMPLO = "cambia_esta_cadena_por_una_aleatoria_de_al_menos_32"

ESQUEMAS_DE_ORIGEN = ("http://", "https://")

_ADAPTADOR_POSTGRES: TypeAdapter[Any] = TypeAdapter(PostgresDsn)
_ADAPTADOR_REDIS: TypeAdapter[Any] = TypeAdapter(RedisDsn)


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

    # `SecretStr` y no `PostgresDsn`: el DSN lleva la contraseña. El formato se
    # valida igual, en el validador de abajo.
    database_url: SecretStr
    redis_url: SecretStr

    jwt_secret: SecretStr
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_ttl: int = Field(default=900, gt=0)
    idle_session_ttl: int = Field(default=1800, gt=0)

    # Lista separada por comas, no JSON: se escribe a mano en un `.env`.
    cors_origins: str = "http://localhost:3000"

    @field_validator("database_url", mode="before")
    @classmethod
    def _formato_de_postgres(cls, valor: Any) -> Any:
        return _validar_url(_ADAPTADOR_POSTGRES, valor)

    @field_validator("redis_url", mode="before")
    @classmethod
    def _formato_de_redis(cls, valor: Any) -> Any:
        return _validar_url(_ADAPTADOR_REDIS, valor)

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
    def _origenes_utilizables(cls, valor: str) -> str:
        origenes = _separar(valor)
        if not origenes:
            raise ValueError("debe declarar al menos un origen")
        for origen in origenes:
            _revisar_origen(origen)
        return valor

    @model_validator(mode="after")
    def _secreto_apto_para_produccion(self) -> Settings:
        """En producción no vale el relleno del ejemplo ni un `aaaa…`."""
        if self.environment != "production":
            return self

        secreto = self.jwt_secret.get_secret_value()
        if secreto == SECRETO_DE_EJEMPLO:
            raise ValueError(
                "JWT_SECRET sigue siendo el valor de ejemplo, que es público: "
                "genera uno propio antes de desplegar"
            )
        if len(set(secreto)) < VARIEDAD_MINIMA_DEL_SECRETO:
            raise ValueError("JWT_SECRET tiene muy poca variedad de caracteres para producción")
        return self

    @property
    def origenes_cors(self) -> list[str]:
        return _separar(self.cors_origins)

    @property
    def database_url_redactada(self) -> str:
        """Para diagnosticar: conserva host, puerto y base, tapa la contraseña."""
        return ocultar_credenciales(self.database_url.get_secret_value())

    @property
    def redis_url_redactada(self) -> str:
        return ocultar_credenciales(self.redis_url.get_secret_value())


def _validar_url(adaptador: TypeAdapter[Any], valor: Any) -> Any:
    """Comprueba el formato del DSN sin dejar que el valor entre en el error."""
    if isinstance(valor, SecretStr):
        valor = valor.get_secret_value()
    if not isinstance(valor, str):
        return valor
    try:
        adaptador.validate_python(valor)
    except ValidationError as fallo:
        raise ValueError(fallo.errors()[0]["msg"]) from None
    return valor


def _revisar_origen(origen: str) -> None:
    """`*` y `null` son, en la práctica, «cualquier página»."""
    if origen == "*" or "*" in origen:
        raise ValueError(
            "el comodín '*' no se admite: la API responde con credenciales y "
            "eso dejaría a cualquier página leer respuestas autenticadas"
        )
    if origen.lower() == "null":
        raise ValueError(
            "el origen 'null' no se admite: lo envía cualquier iframe con sandbox, "
            "así que autoriza a todo el mundo"
        )
    if not origen.lower().startswith(ESQUEMAS_DE_ORIGEN):
        raise ValueError(f"cada origen debe empezar por http:// o https:// ({origen!r})")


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
        # Un validador de modelo no señala a un campo concreto: su `loc` va vacío.
        variable = ".".join(str(parte) for parte in detalle["loc"]).upper() or "CONFIGURACIÓN"
        lineas.append(f"  · {variable}: {detalle['msg']}")
    lineas.append("Referencia de variables: .env.example")
    return "\n".join(lineas)
