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
from pydantic import BaseModel, field_validator
from sqlalchemy.exc import ProgrammingError
from starlette.exceptions import HTTPException as ExcepcionHTTP
from starlette.responses import StreamingResponse

from src.core.correlacion import CABECERA_CORRELACION
from src.core.errors import (
    DomainError,
    NotFoundError,
    PermissionDeniedError,
    QuotaExceededError,
    UpstreamError,
    ValidationError,
)
from src.core.manejadores import MENSAJE_INTERNO

CLAVES_DEL_SOBRE = {"success", "data", "error", "meta"}

MENSAJE_DE_LA_EXCEPCION = "el servicio de informes reventó por dentro"

# Un error de asyncpg trae la consulta entera: nombres de tabla y de columna, y a
# veces la cadena de conexión. Nada de esto puede llegar al cliente.
CONSULTA_FILTRADA = "SELECT users.password_hash FROM users WHERE users.tenant_id = $1"
DETALLE_DE_POSTGRES = 'relation "users" does not exist'

# Lo que arrastra un `detail` de 5xx cuando alguien reenvía el error de origen.
DSN_EN_EL_DETALLE = "postgresql://analytics:clave_del_upstream@db:5432/analytics"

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


async def _estalla_a_media_respuesta() -> StreamingResponse:
    async def trozos() -> AsyncIterator[bytes]:
        yield "lo primero ya salió".encode()
        raise RuntimeError(MENSAJE_DE_LA_EXCEPCION)

    return StreamingResponse(trozos(), media_type="text/plain")


async def _no_disponible() -> None:
    """`raise HTTPException(5xx, detail=str(e))` es el patrón que hay que blindar."""
    raise ExcepcionHTTP(status_code=503, detail=f"upstream caído: {DSN_EN_EL_DETALLE}")


class Promocion(BaseModel):
    codigo: str

    @field_validator("codigo")
    @classmethod
    def _formato(cls, valor: str) -> str:
        # Interpolar el valor recibido en el mensaje es justo lo que no hay que
        # hacer; el manejador tiene que taparlo igualmente.
        raise ValueError(f"código no reconocido: {valor}")


async def _promocion(promocion: Promocion) -> None: ...


async def _detalle_estructurado() -> None:
    """Nada impide que un `detail` sea un objeto; el sobre solo publica texto."""
    raise ExcepcionHTTP(status_code=400, detail={"motivo": "cuerpo ilegible"})


@pytest.fixture
def app_con_rutas_de_prueba(app: FastAPI) -> FastAPI:
    app.add_api_route("/prueba/estalla", _estalla, methods=["GET"])
    app.add_api_route("/prueba/base-de-datos", _falla_la_base_de_datos, methods=["GET"])
    app.add_api_route("/prueba/cuenta", _cuenta, methods=["GET"])
    app.add_api_route("/prueba/dominio/{clave}", _dominio, methods=["GET"])
    app.add_api_route("/prueba/estalla-a-medias", _estalla_a_media_respuesta, methods=["GET"])
    app.add_api_route("/prueba/no-disponible", _no_disponible, methods=["GET"])
    app.add_api_route("/prueba/detalle-estructurado", _detalle_estructurado, methods=["GET"])
    app.add_api_route("/prueba/promocion", _promocion, methods=["POST"])
    return app


async def _cliente_sobre(app: FastAPI, *, repropagar: bool) -> AsyncIterator[AsyncClient]:
    try:
        async with LifespanManager(app):
            transporte = ASGITransport(app=app, raise_app_exceptions=repropagar)
            async with AsyncClient(transport=transporte, base_url="http://test") as cliente:
                yield cliente
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
async def cliente_con_rutas(app_con_rutas_de_prueba: FastAPI) -> AsyncIterator[AsyncClient]:
    """Cliente estricto: si una excepción se escapara de la app, el test lo vería.

    Es a propósito. `MiddlewareDeErrores` tiene que convertirla en respuesta
    dentro de la pila; que llegue hasta aquí significa que salió por fuera de
    CORS, y entonces el navegador la bloquearía.
    """
    async for cliente in _cliente_sobre(app_con_rutas_de_prueba, repropagar=True):
        yield cliente


@pytest.fixture
async def cliente_tolerante(app_con_rutas_de_prueba: FastAPI) -> AsyncIterator[AsyncClient]:
    """Para el único caso que sí se propaga: la respuesta ya empezó a viajar."""
    async for cliente in _cliente_sobre(app_con_rutas_de_prueba, repropagar=False):
        yield cliente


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
    cliente_con_rutas: AsyncClient,
) -> None:
    respuesta = await cliente_con_rutas.get("/prueba/estalla")

    assert respuesta.status_code == 500
    cuerpo = respuesta.json()
    assert set(cuerpo) == CLAVES_DEL_SOBRE
    assert cuerpo["success"] is False
    assert cuerpo["data"] is None
    assert MENSAJE_DE_LA_EXCEPCION not in respuesta.text
    assert "RuntimeError" not in respuesta.text


async def test_la_respuesta_de_500_trae_identificador_de_correlacion(
    cliente_con_rutas: AsyncClient,
) -> None:
    respuesta = await cliente_con_rutas.get("/prueba/estalla")

    correlacion = respuesta.json()["error"]["correlation_id"]
    assert correlacion
    # El mismo identificador por la cabecera: el cliente puede citarlo aunque no
    # llegue a parsear el cuerpo.
    assert respuesta.headers[CABECERA_CORRELACION] == correlacion


async def test_el_detalle_tecnico_queda_en_el_log_del_servidor(
    cliente_con_rutas: AsyncClient, log_capturado: RegistroEnMemoria
) -> None:
    respuesta = await cliente_con_rutas.get("/prueba/estalla")

    assert MENSAJE_DE_LA_EXCEPCION in log_capturado.texto
    assert respuesta.json()["error"]["correlation_id"] in log_capturado.texto


async def test_un_fallo_de_base_de_datos_no_filtra_el_esquema(
    cliente_con_rutas: AsyncClient,
) -> None:
    """CA-6: ni `str(e)`, ni nombres de tabla, ni columnas."""
    respuesta = await cliente_con_rutas.get("/prueba/base-de-datos")

    assert respuesta.status_code == 500
    for fragmento in ("password_hash", "users", "SELECT", DETALLE_DE_POSTGRES):
        assert fragmento not in respuesta.text


# ── Excepciones de dominio ──────────────────────────────────────────────────


@pytest.mark.parametrize(("clave", "estado"), [(c, e) for c, (_, e) in FABRICAS.items()])
async def test_la_excepcion_de_dominio_llega_traducida(
    cliente_con_rutas: AsyncClient, clave: str, estado: int
) -> None:
    respuesta = await cliente_con_rutas.get(f"/prueba/dominio/{clave}")

    assert respuesta.status_code == estado
    cuerpo = respuesta.json()
    assert set(cuerpo) == CLAVES_DEL_SOBRE
    assert cuerpo["success"] is False
    assert cuerpo["error"]["code"] == clave


# ── Validación de entrada ───────────────────────────────────────────────────


async def test_la_entrada_invalida_responde_422_señalando_el_campo(
    cliente_con_rutas: AsyncClient,
) -> None:
    respuesta = await cliente_con_rutas.get("/prueba/cuenta", params={"cantidad": "muchas"})

    assert respuesta.status_code == 422
    cuerpo = respuesta.json()
    assert cuerpo["success"] is False
    assert cuerpo["data"] is None
    assert [campo["field"] for campo in cuerpo["error"]["fields"]] == ["cantidad"]


async def test_el_error_de_validacion_no_devuelve_el_valor_recibido(
    cliente_con_rutas: AsyncClient,
) -> None:
    """Lo enviado puede ser una contraseña mal puesta en el campo equivocado."""
    respuesta = await cliente_con_rutas.get(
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


async def test_el_500_no_pierde_las_cabeceras_de_cors(
    app_con_rutas_de_prueba: FastAPI, cliente_con_rutas: AsyncClient
) -> None:
    """Sin `Access-Control-Allow-Origin` el navegador bloquea el cuerpo.

    Y con el cuerpo se pierde el identificador de correlación, que es lo único
    que el usuario puede citar para que alguien encuentre su traza. El manejador
    de `Exception` que instala Starlette responde por fuera de CORS; por eso lo
    atrapa antes `MiddlewareDeErrores`.
    """
    origen = app_con_rutas_de_prueba.state.settings.origenes_cors[0]

    respuesta = await cliente_con_rutas.get("/prueba/estalla", headers={"Origin": origen})

    assert respuesta.status_code == 500
    assert respuesta.headers["access-control-allow-origin"] == origen


async def test_un_fallo_a_media_respuesta_no_se_reescribe(
    cliente_tolerante: AsyncClient,
) -> None:
    """Con el estado ya enviado no hay 500 posible: sube y lo registra el servidor.

    Importa para el stream del chat (E05): cortar a medias no puede convertirse
    en un 200 con el sobre puesto encima de lo ya emitido.
    """
    respuesta = await cliente_tolerante.get("/prueba/estalla-a-medias")

    assert respuesta.status_code == 200
    assert MENSAJE_DE_LA_EXCEPCION not in respuesta.text


async def test_un_error_http_de_servidor_conserva_su_codigo_pero_no_su_detalle(
    cliente_con_rutas: AsyncClient,
) -> None:
    """CA-6 por el camino de `HTTPException`, no solo por el del 500.

    El `detail` de un 5xx suele ser el error de origen tal cual, con la cadena
    de conexión dentro. Para un 5xx con texto propio está `UpstreamError`.
    """
    respuesta = await cliente_con_rutas.get("/prueba/no-disponible")

    assert respuesta.status_code == 503
    cuerpo = respuesta.json()
    assert cuerpo["error"]["code"] == "servicio_no_disponible"
    assert cuerpo["error"]["message"] == MENSAJE_INTERNO
    assert "clave_del_upstream" not in respuesta.text
    assert "postgresql" not in respuesta.text


async def test_el_detalle_del_5xx_si_queda_en_el_log(
    cliente_con_rutas: AsyncClient, log_capturado: RegistroEnMemoria
) -> None:
    await cliente_con_rutas.get("/prueba/no-disponible")

    assert "upstream caído" in log_capturado.texto
    # En el log, pero redactado: el filtro de US-00-02 también cubre esto.
    assert "clave_del_upstream" not in log_capturado.texto


async def test_un_validador_propio_no_puede_devolver_lo_que_envio_el_cliente(
    cliente_con_rutas: AsyncClient,
) -> None:
    """La regla es no interpolar el valor en el mensaje; esto es la red debajo."""
    respuesta = await cliente_con_rutas.post(
        "/prueba/promocion", json={"codigo": "password=SuperSecreta123"}
    )

    assert respuesta.status_code == 422
    assert [campo["field"] for campo in respuesta.json()["error"]["fields"]] == ["codigo"]
    assert "SuperSecreta123" not in respuesta.text


async def test_un_detalle_que_no_es_texto_no_rompe_el_sobre(
    cliente_con_rutas: AsyncClient,
) -> None:
    respuesta = await cliente_con_rutas.get("/prueba/detalle-estructurado")

    assert respuesta.status_code == 400
    cuerpo = respuesta.json()
    assert cuerpo["error"]["code"] == "peticion_invalida"
    assert isinstance(cuerpo["error"]["message"], str)


async def test_el_openapi_publica_la_forma_del_error(cliente: AsyncClient) -> None:
    """Quien integra tiene que ver en `/docs` qué le llega cuando algo falla."""
    esquema = (await cliente.get("/openapi.json")).json()

    respuestas = esquema["paths"]["/health"]["get"]["responses"]
    assert "500" in respuestas
    referencia = respuestas["500"]["content"]["application/json"]["schema"]["$ref"]
    assert "ApiResponse" in referencia


async def test_cada_peticion_recibe_su_propia_correlacion(cliente: AsyncClient) -> None:
    primera = await cliente.get("/health")
    segunda = await cliente.get("/health")

    assert primera.headers[CABECERA_CORRELACION]
    assert primera.headers[CABECERA_CORRELACION] != segunda.headers[CABECERA_CORRELACION]


async def test_la_correlacion_del_cliente_no_se_reutiliza(cliente: AsyncClient) -> None:
    """Entra en cada línea de log: aceptarla del cliente es inyectar en el log."""
    respuesta = await cliente.get("/health", headers={CABECERA_CORRELACION: "inyectado\nFATAL"})

    assert respuesta.headers[CABECERA_CORRELACION] != "inyectado\nFATAL"
