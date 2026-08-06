"""Configuración validada al arranque (US-00-02).

El servicio se niega a arrancar con una configuración incompleta o inválida, y
el error que emite nombra la variable sin revelar su valor: un mensaje de error
que imprime el secreto lo publica en los logs del orquestador.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

import pytest

from src.core.config import ConfiguracionInvalida, Settings, cargar_settings

# El ejemplo vive en la raíz del repositorio, que no es el contexto del
# contenedor: `compose.override.yaml` lo monta y dice dónde.
RUTA_EJEMPLO = Path(os.environ.get("ENV_EXAMPLE_PATH", "/repo/.env.example"))

CONTRASENA_DE_BD = "contrasena_secreta_de_la_base"
SECRETO_JWT = "un_secreto_de_al_menos_treinta_y_dos_caracteres"

ENTORNO_MINIMO = {
    "DATABASE_URL": f"postgresql+asyncpg://analytics:{CONTRASENA_DE_BD}@db:5432/analytics",
    "REDIS_URL": "redis://redis:6379/0",
    "JWT_SECRET": SECRETO_JWT,
}


@pytest.fixture
def entorno(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """Aísla el test del entorno real del contenedor.

    Borra toda variable del esquema y deja solo lo que el test pida, para que un
    `DATABASE_URL` presente en el contenedor no enmascare un fallo de validación.
    """
    for campo in Settings.model_fields:
        monkeypatch.delenv(campo.upper(), raising=False)

    def configurar(**variables: str | None) -> None:
        for clave, valor in {**ENTORNO_MINIMO, **variables}.items():
            if valor is None:
                monkeypatch.delenv(clave, raising=False)
            else:
                monkeypatch.setenv(clave, valor)

    return configurar


def test_falla_nombrando_la_variable_requerida_que_falta(entorno: Callable[..., None]) -> None:
    entorno(JWT_SECRET=None)

    with pytest.raises(ConfiguracionInvalida) as fallo:
        cargar_settings()

    assert "JWT_SECRET" in str(fallo.value)


def test_falla_indicando_el_campo_y_la_razon_cuando_el_tipo_es_invalido(
    entorno: Callable[..., None],
) -> None:
    entorno(ACCESS_TOKEN_TTL="quince_minutos")

    with pytest.raises(ConfiguracionInvalida) as fallo:
        cargar_settings()

    mensaje = str(fallo.value)
    assert "ACCESS_TOKEN_TTL" in mensaje
    assert "quince_minutos" not in mensaje, "el mensaje no debe repetir el valor recibido"


def test_falla_cuando_la_url_esta_malformada(entorno: Callable[..., None]) -> None:
    entorno(DATABASE_URL="esto-no-es-una-url")

    with pytest.raises(ConfiguracionInvalida) as fallo:
        cargar_settings()

    assert "DATABASE_URL" in str(fallo.value)


def test_el_error_no_revela_el_valor_del_secreto(entorno: Callable[..., None]) -> None:
    """CA-3: un `JWT_SECRET` demasiado corto se rechaza, pero no se imprime."""
    entorno(JWT_SECRET="corto")

    with pytest.raises(ConfiguracionInvalida) as fallo:
        cargar_settings()

    mensaje = str(fallo.value)
    assert "JWT_SECRET" in mensaje
    assert "corto" not in mensaje


def test_usa_los_valores_por_defecto_cuando_falta_una_variable_opcional(
    entorno: Callable[..., None],
) -> None:
    entorno()

    settings = cargar_settings()

    assert settings.environment == "development"
    assert settings.jwt_algorithm == "HS256"
    assert settings.log_level == "INFO"
    assert settings.access_token_ttl > 0


def test_repr_redacta_el_secreto_y_la_contrasena_de_la_base(
    entorno: Callable[..., None],
) -> None:
    entorno()

    settings = cargar_settings()
    representacion = repr(settings)

    assert SECRETO_JWT not in representacion
    assert CONTRASENA_DE_BD not in representacion
    # Sigue siendo útil para diagnosticar: los nombres están, los valores no.
    assert "jwt_secret" in representacion
    assert "db:5432" in representacion


def test_el_volcado_del_modelo_tambien_redacta(entorno: Callable[..., None]) -> None:
    entorno()

    volcado = str(cargar_settings().model_dump())

    assert SECRETO_JWT not in volcado
    assert CONTRASENA_DE_BD not in volcado


def test_rechaza_el_comodin_en_los_origenes_de_cors(entorno: Callable[..., None]) -> None:
    """Wildcard combinado con credenciales es un fallo de seguridad, no una comodidad."""
    entorno(CORS_ORIGINS="*")

    with pytest.raises(ConfiguracionInvalida) as fallo:
        cargar_settings()

    assert "CORS_ORIGINS" in str(fallo.value)


def test_rechaza_una_lista_de_origenes_vacia(entorno: Callable[..., None]) -> None:
    """Vacío no es «permitir todo»: es una configuración que nadie quiso escribir."""
    entorno(CORS_ORIGINS="   ")

    with pytest.raises(ConfiguracionInvalida) as fallo:
        cargar_settings()

    assert "CORS_ORIGINS" in str(fallo.value)


def test_env_example_declara_todas_las_variables_requeridas() -> None:
    """CA-7: el esquema y `.env.example` no pueden divergir sin que un test lo diga."""
    assert RUTA_EJEMPLO.is_file(), (
        f"no se encuentra {RUTA_EJEMPLO}: revisa el montaje de `.env.example` "
        f"en compose.override.yaml"
    )

    declaradas = {
        linea.split("=", 1)[0].strip()
        for linea in RUTA_EJEMPLO.read_text(encoding="utf-8").splitlines()
        if "=" in linea and not linea.lstrip().startswith("#")
    }
    requeridas = {
        nombre.upper() for nombre, campo in Settings.model_fields.items() if campo.is_required()
    }

    assert requeridas <= declaradas, f"faltan en .env.example: {sorted(requeridas - declaradas)}"
