"""Regenera PRODUCTO_FINAL.zip con el estado actual del repositorio.

Uso: python scripts/empaquetar.py
El ZIP es un artefacto derivado: nunca edite dentro de él.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "PRODUCTO_FINAL.zip"
INCLUIR = ("src", "docs", "esquemas", "tests", "presentacion", "scripts")
ARCHIVOS = (
    "README.md", "LICENSE", "pyproject.toml", ".gitignore",
    "ENTREGA_Revision.html", "DEMO_interfaz.html",
)
EXCLUIR_PARTES = {"__pycache__", ".git", ".venv", "venv", ".pytest_cache", "build", "dist"}
EXCLUIR_SUFIXOS = (".pyc", ".db", ".db-wal", ".db-shm")


def principal() -> None:
    rutas: list[Path] = []
    for nombre in INCLUIR:
        rutas += [p for p in (RAIZ / nombre).rglob("*") if p.is_file()]
    rutas += [RAIZ / nombre for nombre in ARCHIVOS if (RAIZ / nombre).is_file()]

    with zipfile.ZipFile(DESTINO, "w", zipfile.ZIP_DEFLATED) as zipa:
        for ruta in sorted(rutas):
            if EXCLUIR_PARTES.intersection(ruta.parts) or ruta.name.endswith(EXCLUIR_SUFIXOS):
                continue
            zipa.write(ruta, ruta.relative_to(RAIZ).as_posix())
    print(f"Generado {DESTINO.name}: {len(zipa.namelist())} archivos")


if __name__ == "__main__":
    principal()
