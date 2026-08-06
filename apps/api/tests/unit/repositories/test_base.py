"""El repositorio base no deja consultar sin tenant (US-00-03 · CA-8).

No basta con que el filtro exista: tiene que ser imposible de omitir. Un
`tenant_id` opcional en la firma es una fuga esperando a que alguien tenga prisa.
"""

from __future__ import annotations

import inspect
from uuid import uuid4

import pytest

from src.models import Tenant, Usuario
from src.repositories.base import RepositorioBase

METODOS_PUBLICOS = [
    nombre
    for nombre, _ in inspect.getmembers(RepositorioBase, inspect.isfunction)
    if not nombre.startswith("_")
]


class RepositorioDeUsuarios(RepositorioBase[Usuario]):
    modelo = Usuario


def test_el_tenant_es_obligatorio_en_la_construccion() -> None:
    parametro = inspect.signature(RepositorioBase.__init__).parameters["tenant_id"]

    assert parametro.default is inspect.Parameter.empty


def test_ningun_metodo_publico_acepta_un_tenant() -> None:
    """Si un método lo aceptara, se podría pedir el de otro y el filtro sobraría."""
    for nombre in METODOS_PUBLICOS:
        parametros = inspect.signature(getattr(RepositorioBase, nombre)).parameters

        assert "tenant_id" not in parametros, f"{nombre} deja elegir el tenant"


@pytest.mark.parametrize("tenant", [None, ""])
def test_rechaza_un_tenant_vacio(tenant: object) -> None:
    with pytest.raises(ValueError, match="tenant"):
        RepositorioDeUsuarios(sesion=None, tenant_id=tenant)  # type: ignore[arg-type]


def test_la_subclase_declara_su_modelo() -> None:
    class SinModelo(RepositorioBase[Usuario]):
        pass

    with pytest.raises(NotImplementedError, match="modelo"):
        SinModelo(sesion=None, tenant_id=uuid4())  # type: ignore[arg-type]


def test_hay_un_solo_sitio_donde_se_filtra_por_tenant() -> None:
    """El filtro vive en `_consulta_base`; si se duplica, un día divergen."""
    fuente = inspect.getsource(RepositorioBase)

    assert fuente.count("columna_tenant() ==") == 1


def test_un_modelo_sin_tenant_id_falla_en_vez_de_filtrar_por_id() -> None:
    """Deducirlo escondía el error de modelado detrás de un resultado vacío."""

    class RepositorioDeTenants(RepositorioBase[Tenant]):
        modelo = Tenant

    with pytest.raises(NotImplementedError, match="el_id_es_el_tenant"):
        RepositorioDeTenants(sesion=None, tenant_id=uuid4())  # type: ignore[arg-type]


def test_el_repositorio_del_tenant_lo_declara_explicitamente() -> None:
    class RepositorioDeTenants(RepositorioBase[Tenant]):
        modelo = Tenant
        el_id_es_el_tenant = True

    assert RepositorioDeTenants.columna_tenant() is Tenant.id
