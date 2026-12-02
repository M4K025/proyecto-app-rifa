"""Regenera todos los derivados de la presentación.

- .md -> .txt (stdlib)
- DIAPOSITIVAS.md -> DIAPOSITIVAS.pptx (requiere python-pptx; `pip install -e .[pptx]`)
- reempaqueta PRODUCTO_FINAL.zip

Uso: python scripts/regenerar_presentacion.py
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from scripts.md_a_txt import main as md_a_txt_main  # noqa: E402


def main() -> int:
    md_a_txt_main([str(RAIZ / "presentacion"), str(RAIZ / "docs"), str(RAIZ / "README.md")])
    try:
        from scripts.generar_pptx import main as pptx_main
        pptx_main([str(RAIZ / "presentacion" / "DIAPOSITIVAS.md")])
    except SystemExit:
        print("(omito .pptx: python-pptx no disponible)")
    from scripts.empaquetar import principal as empaquetar_principal
    empaquetar_principal()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
