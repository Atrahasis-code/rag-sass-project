"""Lo que el 422 le cuenta al cliente (US-00-04 · CA-3, CA-6).

El error de Pydantic trae más de lo que se puede publicar. Aquí se fija qué parte
cruza el borde: el nombre del campo y el motivo, nada más.
"""

from __future__ import annotations

from src.core.manejadores import CAMPO_SIN_LOCALIZAR, _campos_invalidos


def test_el_campo_pierde_el_origen_y_conserva_la_ruta() -> None:
    campos = _campos_invalidos([{"loc": ("body", "filtros", 0, "desde"), "msg": "requerido"}])

    assert campos[0].field == "filtros.0.desde"
    assert campos[0].message == "requerido"


def test_un_error_sin_localizacion_no_deja_el_campo_vacio() -> None:
    """Un cuerpo ilegible falla antes de poder atribuirse a un campo."""
    campos = _campos_invalidos([{"msg": "el cuerpo no es JSON válido"}])

    assert campos[0].field == CAMPO_SIN_LOCALIZAR


def test_no_se_devuelve_el_valor_que_envio_el_cliente() -> None:
    """Puede ser una contraseña escrita en el campo equivocado."""
    campos = _campos_invalidos(
        [
            {
                "loc": ("body", "correo"),
                "msg": "no es una dirección válida",
                "input": "contrasena_puesta_donde_no_toca",
                "ctx": {"reason": "contrasena_puesta_donde_no_toca"},
            }
        ]
    )

    assert "contrasena_puesta_donde_no_toca" not in campos[0].model_dump_json()


def test_un_solo_origen_en_la_localizacion_se_conserva() -> None:
    """`("query",)` a secas señala la cadena de consulta entera, no un campo."""
    campos = _campos_invalidos([{"loc": ("query",), "msg": "no se pudo interpretar"}])

    assert campos[0].field == "query"
