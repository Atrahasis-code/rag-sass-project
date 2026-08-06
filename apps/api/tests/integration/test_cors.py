"""CORS por entorno (US-00-02).

La lista de orígenes sale de la configuración, nunca del comodín: `*` combinado
con credenciales deja que cualquier página lea respuestas autenticadas del usuario.
"""

from __future__ import annotations

from httpx import AsyncClient

ORIGEN_PERMITIDO = "http://localhost:3000"
ORIGEN_AJENO = "http://sitio-de-otro.example"


async def test_permite_el_origen_configurado(cliente: AsyncClient) -> None:
    respuesta = await cliente.get("/health", headers={"Origin": ORIGEN_PERMITIDO})

    assert respuesta.status_code == 200
    assert respuesta.headers["access-control-allow-origin"] == ORIGEN_PERMITIDO


async def test_no_autoriza_un_origen_que_no_esta_en_la_lista(cliente: AsyncClient) -> None:
    respuesta = await cliente.get("/health", headers={"Origin": ORIGEN_AJENO})

    # La petición se sirve —CORS lo aplica el navegador—, pero sin la cabecera
    # que autorizaría a ese origen a leer la respuesta.
    assert respuesta.status_code == 200
    assert "access-control-allow-origin" not in respuesta.headers


async def test_la_verificacion_previa_no_devuelve_comodin(cliente: AsyncClient) -> None:
    respuesta = await cliente.options(
        "/health",
        headers={
            "Origin": ORIGEN_PERMITIDO,
            "Access-Control-Request-Method": "GET",
        },
    )

    assert respuesta.headers.get("access-control-allow-origin") != "*"
