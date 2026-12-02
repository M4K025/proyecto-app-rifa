"""Entry point clásico: ``python ./src/app.py``.

La lógica de composición vive en ``rifa_app.fabrica`` para que también funcione
con ``python -m rifa_app`` y con el paquete instalado.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rifa_app.configuracion import RUTA_DB  # noqa: E402
from rifa_app.fabrica import crear_api, crear_api_memoria  # noqa: E402
from rifa_app.frontend import cli_main  # noqa: E402

__all__ = ["crear_api", "crear_api_memoria"]


if __name__ == "__main__":
    aplicacion, base = crear_api(RUTA_DB, sembrar_rifa=True)
    try:
        cli_main(aplicacion)
    finally:
        base.close()
