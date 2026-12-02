"""Lanzador desde la raíz del proyecto — funciona sin PYTHONPATH.

    python rifa.py            -> abre la web en http://127.0.0.1:8000
    python rifa.py --puerto 8001
    python rifa.py --cli      -> menú de terminal

También: doble clic en run.bat (Windows) o run.ps1 (PowerShell).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from rifa_app.__main__ import main  # noqa: E402


if __name__ == "__main__":
    argumentos = [arg for arg in sys.argv[1:] if arg != "--cli"]
    if "--cli" not in sys.argv[1:] and "--servir" not in argumentos:
        argumentos = ["--servir", *argumentos]
        print("Abriendo la aplicación web. Presione Ctrl+C para detener el servidor.")
    raise SystemExit(main(argumentos))
