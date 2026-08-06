"""Configuración validada al arranque (US-00-02).

El servicio se niega a arrancar con una configuración incompleta o inválida, y
el error que emite nombra la variable sin revelar su valor: un mensaje de error
que imprime el secreto lo publica en los logs del orquestador.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable
from pathlib import Path

import pytest

from src.core.config import (
    SECRETO_DE_EJEMPLO,
    ConfiguracionInvalida,
    Settings,
    cargar_settings,
)
from src.core.logging import FiltroDeSecretos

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


def test_falla_cuando_la_url_malformada_lleva_credenciales_dentro(
    entorno: Callable[..., None],
) -> None:
    """Una URL rota también es un secreto: el error no puede repetirla."""
    entorno(DATABASE_URL=f"esto-no-es-una-url://analytics:{CONTRASENA_DE_BD}@db")

    with pytest.raises(ConfiguracionInvalida) as fallo:
        cargar_settings()

    assert CONTRASENA_DE_BD not in str(fallo.value)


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


@pytest.mark.parametrize(
    "serializar",
    [
        pytest.param(lambda s: str(s.model_dump()), id="model_dump"),
        pytest.param(lambda s: s.model_dump_json(), id="model_dump_json"),
        pytest.param(lambda s: str(s.model_dump(mode="json")), id="model_dump_modo_json"),
        pytest.param(lambda s: str(dict(s)), id="dict"),
        pytest.param(lambda s: str(list(s)), id="iteracion"),
        pytest.param(str, id="str"),
    ],
)
def test_ningun_camino_de_serializacion_expone_un_secreto(
    entorno: Callable[..., None], serializar: Callable[..., str]
) -> None:
    """`model_dump_json`, `dict()` e iterar el modelo no pasan por `model_dump()`.

    Protegerlos uno a uno es cuestión de acordarse; que lo garantice el tipo, no.
    """
    entorno()
    settings = cargar_settings()

    salida = serializar(settings)

    assert SECRETO_JWT not in salida
    assert CONTRASENA_DE_BD not in salida


def test_las_urls_redactadas_conservan_el_destino(entorno: Callable[..., None]) -> None:
    entorno()

    settings = cargar_settings()

    assert CONTRASENA_DE_BD not in settings.database_url_redactada
    assert "db:5432/analytics" in settings.database_url_redactada
    assert "redis:6379" in settings.redis_url_redactada


def test_redis_con_contrasena_y_sin_usuario_tambien_se_redacta(
    entorno: Callable[..., None],
) -> None:
    """`redis://:clave@host` es el formato normal de un Redis gestionado."""
    clave = "clave_solo_de_redis"
    entorno(REDIS_URL=f"redis://:{clave}@redis:6379/0")

    settings = cargar_settings()

    assert clave not in settings.redis_url_redactada
    assert clave not in repr(settings)
    assert clave not in settings.model_dump_json()


def test_el_secreto_de_ejemplo_no_vale_en_produccion(entorno: Callable[..., None]) -> None:
    """Está en el historial público del repositorio: no es un secreto."""
    entorno(ENVIRONMENT="production", JWT_SECRET=SECRETO_DE_EJEMPLO)

    with pytest.raises(ConfiguracionInvalida) as fallo:
        cargar_settings()

    assert "JWT_SECRET" in str(fallo.value)


def test_el_secreto_de_ejemplo_no_estorba_en_desarrollo(entorno: Callable[..., None]) -> None:
    entorno(ENVIRONMENT="development", JWT_SECRET=SECRETO_DE_EJEMPLO)

    assert cargar_settings().environment == "development"


def test_rechaza_el_comodin_en_los_origenes_de_cors(entorno: Callable[..., None]) -> None:
    """Wildcard combinado con credenciales es un fallo de seguridad, no una comodidad."""
    entorno(CORS_ORIGINS="*")

    with pytest.raises(ConfiguracionInvalida) as fallo:
        cargar_settings()

    assert "CORS_ORIGINS" in str(fallo.value)


@pytest.mark.parametrize(
    "origenes",
    [
        pytest.param("null", id="null"),
        pytest.param("http://localhost:3000,null", id="null_colado_en_la_lista"),
        pytest.param("https://*.example.com", id="comodin_de_subdominio"),
        pytest.param("localhost:3000", id="sin_esquema"),
    ],
)
def test_rechaza_origenes_que_no_son_un_origen_concreto(
    entorno: Callable[..., None], origenes: str
) -> None:
    """`null` lo envía cualquier iframe con sandbox: autoriza a todo el mundo."""
    entorno(CORS_ORIGINS=origenes)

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


def test_la_url_de_la_configuracion_sale_redactada_del_log(
    entorno: Callable[..., None],
) -> None:
    """Une las dos mitades de CA-4: el objeto de configuración y el filtro del log."""
    entorno()
    settings = cargar_settings()

    registro = logging.LogRecord(
        name="prueba",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="arrancando contra %s",
        args=(settings.database_url.get_secret_value(),),
        exc_info=None,
    )
    FiltroDeSecretos().filter(registro)

    assert CONTRASENA_DE_BD not in registro.getMessage()
    assert "db:5432" in registro.getMessage()
