#!/usr/bin/env python3
"""Guardia de rama y publicación.

Pide confirmación antes de tocar código de implementación cuando el repositorio
no está en condiciones de registrar el cambio con granularidad: se está en `main`,
la rama no corresponde a una historia, o hay commits que nunca se publicaron.

Vigila solo la superficie de implementación (`apps/`, `packages/`, `e2e/`, `infra/`).
La documentación y la configuración del agente se editan sin fricción: una errata
en un epic no merece una rama.

Contrato: hook `PreToolUse` de Claude Code. Recibe el evento por stdin como JSON
y escribe la decisión de permiso en stdout.

Regla de oro, igual que en `tdd-guard.py`: ante cualquier duda, permitir. Sin git,
sin commits o sin remoto, el hook calla.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

# Directorios donde vive el código del producto. Fuera de aquí no se vigila nada.
SUPERFICIE = ("apps", "packages", "e2e", "infra")

# feat/US-00-01-entorno-reproducible
CONVENCION = re.compile(
    r"^(feat|fix|refactor|test|chore|docs|perf|ci)/US-\d{2}-\d{2}(-[a-z0-9]+)+$"
)

TRONCOS = {"main", "master"}


def git(raiz: Path, *args: str) -> str | None:
    """Ejecuta git y devuelve stdout, o None si el comando falla."""
    try:
        r = subprocess.run(
            ["git", "-C", str(raiz), *args],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def en_superficie(rel: Path) -> bool:
    return bool(rel.parts) and rel.parts[0] in SUPERFICIE


def sin_publicar(raiz: Path, rama: str) -> int:
    """Commits en la rama que no están en su upstream.

    Sin upstream se comparan contra el tronco publicado: una rama recién creada
    da 0 —no hay nada que publicar todavía— y una con trabajo dentro da >0.
    """
    upstream = git(raiz, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if upstream:
        return int(git(raiz, "rev-list", "--count", "@{u}..HEAD") or 0)

    for base in ("origin/main", "origin/master", "main", "master"):
        if git(raiz, "rev-parse", "--verify", base) is not None:
            return int(git(raiz, "rev-list", "--count", f"{base}..HEAD") or 0)
    return 0


def revisar(raiz: Path, archivo: Path) -> str | None:
    """Devuelve el motivo por el que hay que preguntar, o None si todo bien."""
    try:
        rel = archivo.relative_to(raiz)
    except ValueError:
        return None  # fuera del proyecto

    if not en_superficie(rel):
        return None
    if git(raiz, "rev-parse", "--git-dir") is None:
        return None  # no es un repositorio
    if git(raiz, "rev-parse", "--verify", "HEAD") is None:
        return None  # sin commits: aún no hay historia que proteger

    rama = git(raiz, "symbolic-ref", "--short", "HEAD")

    if rama is None:
        return (
            "Git: estás en HEAD desprendido, no en una rama.\n\n"
            "Los commits que hagas aquí no cuelgan de ninguna referencia y se pierden "
            "al cambiar de rama. Crea la rama de la historia antes de escribir código:\n"
            "  git switch -c feat/US-NN-MM-<slug>"
        )

    if rama in TRONCOS:
        return (
            f"Git: estás en `{rama}` y vas a tocar `{rel}`.\n\n"
            f"`.claude/docs/quality.md` pide una rama por historia, para que cada "
            f"unidad de trabajo sea revisable y reversible por separado:\n"
            f"  git switch -c feat/US-NN-MM-<slug>\n\n"
            f"El ID sale de `docs/epics/`. Ejemplo: "
            f"`feat/US-00-01-entorno-reproducible`."
        )

    if not CONVENCION.match(rama):
        return (
            f"Git: la rama `{rama}` no sigue la convención del proyecto.\n\n"
            f"  <tipo>/US-NN-MM-<slug>   ej. feat/US-00-01-entorno-reproducible\n\n"
            f"Tipos: feat · fix · refactor · test · chore · docs · perf · ci.\n"
            f"El ID ancla la rama a su historia en `docs/epics/`. Renómbrala con:\n"
            f"  git branch -m feat/US-NN-MM-<slug>"
        )

    pendientes = sin_publicar(raiz, rama)
    if pendientes:
        plural = "commit" if pendientes == 1 else "commits"
        return (
            f"Git: `{rama}` tiene {pendientes} {plural} sin publicar y vas a seguir "
            f"escribiendo sobre ellos.\n\n"
            f"Publica lo que ya está cerrado antes de abrir el siguiente trozo — es "
            f"lo que hace que el historial sirva para volver atrás:\n"
            f"  git push -u origin {rama}\n\n"
            f"Continúa igualmente si el commit anterior y este cambio son la misma "
            f"unidad de trabajo."
        )

    return None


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
