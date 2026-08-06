#!/usr/bin/env python3
"""Speed bump de TDD.

Pide confirmación antes de crear o editar un archivo de código fuente que
todavía no tiene un test asociado. Implementa el flujo de `.claude/docs/quality.md`
(RED antes que GREEN) en el punto donde de verdad se incumple: al escribir código.

Contrato: hook `PreToolUse` de Claude Code. Recibe el evento por stdin como JSON
y escribe la decisión de permiso en stdout.

Regla de oro: ante cualquier duda, permitir. Un hook que corta el trabajo por un
fallo suyo es peor que no tener hook.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Extensiones que consideramos código fuente. El resto (json, md, css, yaml…) no
# se comprueba.
SOURCE_SUFFIXES = {".py", ".ts", ".tsx"}

# Archivos que no exigen test propio, con el motivo por el que se excluyen.
EXEMPT_NAMES = {
    "__init__.py",  # reexportaciones
    "conftest.py",  # es andamiaje de test
}

EXEMPT_PARTS = (
    "tests",
    "__tests__",
    "e2e",
    "node_modules",
    ".next",
    "__pycache__",
    "versions",  # apps/api/.../alembic/versions: revisiones generadas
)


def es_test(ruta: Path) -> bool:
    """El propio archivo es un test."""
    nombre = ruta.name
    return (
        ".test." in nombre
        or ".spec." in nombre
        or nombre.startswith("test_")
        or nombre.endswith("_test.py")
    )


def esta_exento(rel: Path) -> bool:
    nombre = rel.name
    if nombre in EXEMPT_NAMES:
        return True
    if nombre.endswith(".d.ts"):
        return True
    # Config de herramientas: next.config.ts, bunfig, tailwind.config.ts…
    if ".config." in nombre:
        return True
    return any(parte in EXEMPT_PARTS for parte in rel.parts)


def candidatos_backend(raiz: Path, rel: Path) -> tuple[list[Path], list[str]]:
    """apps/api/src/routers/auth.py → apps/api/tests/{unit,integration}/routers/test_auth.py

    Devuelve rutas exactas y patrones de búsqueda. El patrón importa porque un
    módulo suele tener varios tests (`test_auth_login.py`, `test_auth_registro.py`).
    """
    partes = list(rel.parts)
    # Recorta el prefijo del paquete: apps/api/src/… o apps/api/…
    interior = partes[3:] if len(partes) > 3 and partes[2] == "src" else partes[2:]
    if not interior:
        return [], []

    subdir = Path(*interior[:-1]) if len(interior) > 1 else Path()
    stem = Path(interior[-1]).stem
    base = raiz / "apps" / "api" / "tests"

    exactos = [
        base / "unit" / subdir / f"test_{stem}.py",
        base / "integration" / subdir / f"test_{stem}.py",
    ]
    return exactos, [f"test_{stem}*.py"]


def candidatos_frontend(raiz: Path, rel: Path) -> tuple[list[Path], list[str]]:
    """apps/web/src/components/boton.tsx → boton.test.tsx junto al componente."""
    directorio = raiz / rel.parent
    stem = rel.stem
    exactos = [
        directorio / f"{stem}.test.tsx",
        directorio / f"{stem}.test.ts",
    ]
    return exactos, [f"{stem}.test.ts", f"{stem}.test.tsx"]


def buscar(raiz: Path, exactos: list[Path], patrones: list[str], ambitos: list[Path]) -> Path | None:
    for ruta in exactos:
        if ruta.exists():
            return ruta
    for ambito in ambitos:
        if not ambito.is_dir():
            continue
        for patron in patrones:
            for encontrado in ambito.rglob(patron):
                if encontrado.is_file():
                    return encontrado
    return None


def revisar(raiz: Path, archivo: Path) -> str | None:
    """Devuelve el motivo por el que hay que preguntar, o None si todo bien."""
    try:
        rel = archivo.relative_to(raiz)
    except ValueError:
        return None  # fuera del proyecto: no es asunto nuestro

    if archivo.suffix not in SOURCE_SUFFIXES or es_test(rel) or esta_exento(rel):
        return None

    partes = rel.parts
    if len(partes) < 2:
        return None

    if partes[:2] == ("apps", "api"):
        exactos, patrones = candidatos_backend(raiz, rel)
        ambitos = [raiz / "apps" / "api" / "tests"]
        comando = "docker compose exec api pytest"
    elif partes[:2] == ("apps", "web"):
        exactos, patrones = candidatos_frontend(raiz, rel)
        ambitos = [raiz / "apps" / "web" / "src", raiz / "apps" / "web" / "tests"]
        comando = "docker compose exec web bun test"
    elif partes[0] == "packages":
        exactos, patrones = candidatos_frontend(raiz, rel)
        ambitos = [raiz / "packages"]
        comando = "docker compose exec web bun test"
    else:
        return None

    if not exactos:
        return None
    if buscar(raiz, exactos, patrones, ambitos) is not None:
        return None

    esperados = "\n".join(f"  · {r.relative_to(raiz)}" for r in exactos)
    return (
        f"TDD: `{rel}` no tiene test todavía.\n\n"
        f"`.claude/docs/quality.md` pide el test primero (RED → GREEN → refactor). "
        f"Rutas esperadas:\n{esperados}\n\n"
        f"Escribe el test que falla y ejecútalo con `{comando}` antes de seguir.\n"
        f"Continúa igualmente si el caso no lo necesita: un Server Component asíncrono "
        f"(se cubre por E2E), una migración, o un refactor cuyo test vive en otro archivo."
    )


def main() -> int:
    try:
        evento = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0

    if evento.get("tool_name") not in {"Write", "Edit"}:
        return 0

    ruta = (evento.get("tool_input") or {}).get("file_path")
    if not ruta:
        return 0

    raiz = Path(evento.get("cwd") or ".").resolve()
    motivo = revisar(raiz, Path(ruta).resolve())
    if motivo is None:
        return 0

    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": motivo,
            }
        },
        sys.stdout,
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001 — nunca bloquear el trabajo por un fallo del hook
        sys.exit(0)
