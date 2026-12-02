"""Punto de entrada ``python -m rifa_app``."""

from __future__ import annotations

import argparse

from .api import servir
from .configuracion import HOST, PUERTO, RUTA_DB
from .fabrica import crear_api
from .frontend import cli_main


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rifa", description="Rifa App (4 capas POO)")
    parser.add_argument("--servir", action="store_true", help="levantar API HTTP + web")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--puerto", type=int, default=PUERTO)
    parser.add_argument("--db", default=RUTA_DB, help="ruta SQLite")
    parser.add_argument(
        "--sin-rifa-demo",
        action="store_true",
        help="no crear la rifa de ejemplo si la base está vacía",
    )
    args = parser.parse_args(argv)

    api, db = crear_api(args.db, sembrar_rifa=not args.sin_rifa_demo)
    try:
        if args.servir:
            servir(api, args.host, args.puerto)
        else:
            cli_main(api)
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
