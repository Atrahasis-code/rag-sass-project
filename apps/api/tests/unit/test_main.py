"""Arranque de la aplicación (US-00-02 · CA-1).

Con la configuración incompleta el proceso tiene que morir, no arrancar a medias:
un servicio vivo que revienta en la primera petición que usa la variable ausente
convierte un fallo de despliegue en un incidente de producción.
"""

from __future__ import annotations

import pytest

from src.core.config import Settings
from src.main import create_app


@pytest.fixture(autouse=True)
def sin_configuracion(monkeypatch: pytest.MonkeyPatch) -> None:
    for campo in Settings.model_fields:
        monkeypatch.delenv(campo.upper(), raising=False)


def test_create_app_termina_con_codigo_distinto_de_cero(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as salida:
        create_app()

    assert salida.value.code != 0
    assert "DATABASE_URL" in capsys.readouterr().err
