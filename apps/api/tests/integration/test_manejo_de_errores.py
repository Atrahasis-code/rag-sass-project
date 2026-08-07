"""Manejo central de errores extremo a extremo (US-00-04 · CA-3 a CA-6).

Las rutas de prueba se montan sobre la aplicación real —con sus manejadores y su
middleware— y no se publican en el código: sirven para provocar cada clase de
fallo sin inventar endpoints falsos en la API.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Callable, Iterator

import pytest
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import ProgrammingError
from starlette.exceptions import HTTPException as ExcepcionHTTP

from src.core.correlacion import CABECERA_CORRELACION
from src.core.errors import (
    DomainError,
    NotFoundError,
    PermissionDeniedError,
    QuotaExceededError,
    UpstreamError,
    ValidationError,
)

CLAVES_DEL_SOBRE = {"success", "data", "error", "meta"}

MENSAJE_DE_LA_EXCEPCION = "el servicio de informes reventó por dentro"

# Un error de asyncpg trae la consulta entera: nombres de tabla y de columna, y a
# veces la cadena de conexión. Nada de esto puede llegar al cliente.
CONSULTA_FILTRADA = "SELECT users.password_hash FROM users WHERE users.tenant_id = $1"
DETALLE_DE_POSTGRES = 'relation "users" does not exist'

FABRICAS: dict[str, tuple[Callable[[], DomainError], int]] = {
    "no_encontrado": (lambda: NotFoundError("el informe no existe"), 404),
    "acceso_denegado": (lambda: PermissionDeniedError("no puedes tocar este informe"), 403),
    "entrada_invalida": (lambda: ValidationError("el rango de fechas no es válido"), 422),
    "cuota_superada": (lambda: QuotaExceededError("has agotado el plan de este mes"), 429),
    "servicio_externo": (lambda: UpstreamError("el proveedor no respondió"), 502),
}


class RegistroEnMemoria(logging.Handler):
    """Recoge lo que se emite sin depender del manejador que instala la app."""

    def __init__(self) -> None:
        super().__init__()
        self.lineas: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lineas.append(self.format(record))

    @property
    def texto(self) -> str:
        return "\n".join(self.lineas)


async def _estalla() -> None:
    raise RuntimeError(MENSAJE_DE_LA_EXCEPCION)


async def _falla_la_base_de_datos() -> None:
    raise ProgrammingError(CONSULTA_FILTRADA, {}, Exception(DETALLE_DE_POSTGRES))


async def _cuenta(cantidad: int) -> dict[str, int]:
    return {"cantidad": cantidad}


async def _dominio(clave: str) -> None:
    raise FABRICAS[clave][0]()


async def _no_disponible() -> None:
    raise ExcepcionHTTP(status_code=503, detail="mantenimiento en curso")


async def _detalle_estructurado() -> None:
    """Nada impide que un `detail` sea un objeto; el sobre solo publica texto."""
    raise ExcepcionHTTP(status_code=400, detail={"motivo": "cuerpo ilegible"})


@pytest.fixture
def app_con_rutas_de_prueba(app: FastAPI) -> FastAPI:
    app.add_api_route("/prueba/estalla", _estalla, methods=["GET"])
    app.add_api_route("/prueba/base-de-datos", _falla_la_base_de_datos, methods=["GET"])
    app.add_api_route("/prueba/cuenta", _cuenta, methods=["GET"])
    app.add_api_route("/prueba/dominio/{clave}", _dominio, methods=["GET"])
    app.add_api_route("/prueba/no-disponible", _no_disponible, methods=["GET"])
    app.add_api_route("/prueba/detalle-estructurado", _detalle_estructurado, methods=["GET"])
    return app


@pytest.fixture
async def cliente_tolerante(app_con_rutas_de_prueba: FastAPI) -> AsyncIterator[AsyncClient]:
    """Cliente que **no** repropaga la excepción del servidor.

    Starlette vuelve a lanzarla después de responder, para que el servidor la
    registre. Sin esto el test vería la excepción y no la respuesta, que es
    justamente lo que hay que comprobar.
    """
    app = app_con_rutas_de_prueba
    try:
        async with LifespanManager(app):
            transporte = ASGITransport(app=app, raise_app_exceptions=False)
            async with AsyncClient(transport=transporte, base_url="http://test") as cliente:
                yield cliente
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def log_capturado() -> Iterator[RegistroEnMemoria]:
    manejador = RegistroEnMemoria()
    manejador.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    raiz = logging.getLogger()
    raiz.addHandler(manejador)
    try:
        yield manejador
    finally:
        raiz.removeHandler(manejador)


# ── Excepción inesperada ────────────────────────────────────────────────────


async def test_una_excepcion_inesperada_responde_500_generico(
    cliente_tolerante: AsyncClient,
) -> None:
    respuesta = await cliente_tolerante.get("/prueba/estalla")

    assert respuesta.status_code == 500
    cuerpo = respuesta.json()
    assert set(cuerpo) == CLAVES_DEL_SOBRE
    assert cuerpo["success"] is False
    assert cuerpo["data"] is None
    assert MENSAJE_DE_LA_EXCEPCION not in respuesta.text
    assert "RuntimeError" not in respuesta.text


async def test_la_respuesta_de_500_trae_identificador_de_correlacion(
    cliente_tolerante: AsyncClient,
) -> None:
    respuesta = await cliente_tolerante.get("/prueba/estalla")

    correlacion = respuesta.json()["error"]["correlation_id"]
    assert correlacion
    # El mismo identificador por la cabecera: el cliente puede citarlo aunque no
    # llegue a parsear el cuerpo.
    assert respuesta.headers[CABECERA_CORRELACION] == correlacion


async def test_el_detalle_tecnico_queda_en_el_log_del_servidor(
    cliente_tolerante: AsyncClient, log_capturado: RegistroEnMemoria
) -> None:
    respuesta = await cliente_tolerante.get("/prueba/estalla")

    assert MENSAJE_DE_LA_EXCEPCION in log_capturado.texto
    assert respuesta.json()["error"]["correlation_id"] in log_capturado.texto


async def test_un_fallo_de_base_de_datos_no_filtra_el_esquema(
    cliente_tolerante: AsyncClient,
) -> None:
    """CA-6: ni `str(e)`, ni nombres de tabla, ni columnas."""
    respuesta = await cliente_tolerante.get("/prueba/base-de-datos")

    assert respuesta.status_code == 500
    for fragmento in ("password_hash", "users", "SELECT", DETALLE_DE_POSTGRES):
        assert fragmento not in respuesta.text


# ── Excepciones de dominio ──────────────────────────────────────────────────


@pytest.mark.parametrize(("clave", "estado"), [(c, e) for c, (_, e) in FABRICAS.items()])
async def test_la_excepcion_de_dominio_llega_traducida(
    cliente_tolerante: AsyncClient, clave: str, estado: int
) -> None:
    respuesta = await cliente_tolerante.get(f"/prueba/dominio/{clave}")

    assert respuesta.status_code == estado
    cuerpo = respuesta.json()
    assert set(cuerpo) == CLAVES_DEL_SOBRE
    assert cuerpo["success"] is False
    assert cuerpo["error"]["code"] == clave


# ── Validación de entrada ───────────────────────────────────────────────────


async def test_la_entrada_invalida_responde_422_señalando_el_campo(
    cliente_tolerante: AsyncClient,
) -> None:
    respuesta = await cliente_tolerante.get("/prueba/cuenta", params={"cantidad": "muchas"})

    assert respuesta.status_code == 422
    cuerpo = respuesta.json()
    assert cuerpo["success"] is False
    assert cuerpo["data"] is None
    assert [campo["field"] for campo in cuerpo["error"]["fields"]] == ["cantidad"]


async def test_el_error_de_validacion_no_devuelve_el_valor_recibido(
    cliente_tolerante: AsyncClient,
) -> None:
    """Lo enviado puede ser una contraseña mal puesta en el campo equivocado."""
    respuesta = await cliente_tolerante.get(
        "/prueba/cuenta", params={"cantidad": "esto_podria_ser_un_secreto"}
    )

    assert "esto_podria_ser_un_secreto" not in respuesta.text


# ── Errores de HTTP y correlación ───────────────────────────────────────────


async def test_una_ruta_inexistente_tambien_responde_con_el_sobre(
    cliente: AsyncClient,
) -> None:
    respuesta = await cliente.get("/no-existe")

    assert respuesta.status_code == 404
    cuerpo = respuesta.json()
    assert set(cuerpo) == CLAVES_DEL_SOBRE
    assert cuerpo["success"] is False
    assert cuerpo["error"]["message"]


async def test_un_metodo_no_permitido_conserva_la_cabecera_allow(
    cliente: AsyncClient,
) -> None:
    """El sobre no puede costar las cabeceras que exige HTTP."""
    respuesta = await cliente.post("/health")

    assert respuesta.status_code == 405
    assert "Allow" in respuesta.headers
    assert respuesta.json()["success"] is False


async def test_un_error_http_de_servidor_conserva_su_codigo(
    cliente_tolerante: AsyncClient,
) -> None:
    respuesta = await cliente_tolerante.get("/prueba/no-disponible")

    assert respuesta.status_code == 503
    cuerpo = respuesta.json()
    assert cuerpo["error"]["code"] == "servicio_no_disponible"
    assert cuerpo["error"]["message"] == "mantenimiento en curso"


async def test_un_detalle_que_no_es_texto_no_rompe_el_sobre(
    cliente_tolerante: AsyncClient,
) -> None:
    respuesta = await cliente_tolerante.get("/prueba/detalle-estructurado")

    assert respuesta.status_code == 400
    cuerpo = respuesta.json()
    assert cuerpo["error"]["code"] == "peticion_invalida"
    assert isinstance(cuerpo["error"]["message"], str)


async def test_cada_peticion_recibe_su_propia_correlacion(cliente: AsyncClient) -> None:
    primera = await cliente.get("/health")
    segunda = await cliente.get("/health")

    assert primera.headers[CABECERA_CORRELACION]
    assert primera.headers[CABECERA_CORRELACION] != segunda.headers[CABECERA_CORRELACION]


async def test_la_correlacion_del_cliente_no_se_reutiliza(cliente: AsyncClient) -> None:
    """Entra en cada línea de log: aceptarla del cliente es inyectar en el log."""
    respuesta = await cliente.get("/health", headers={CABECERA_CORRELACION: "inyectado\nFATAL"})

    assert respuesta.headers[CABECERA_CORRELACION] != "inyectado\nFATAL"
