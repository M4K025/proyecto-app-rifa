"""Capa FRONTEND: CLI y aplicación web."""

from .app_cli import main as cli_main

PANTALLAS = {
    "Inicio": ["GET /api/rifas", "GET /api/reportes"],
    "Tablero": ["GET /api/rifas/{id}/boletos"],
    "Comprar": ["POST /api/usuarios", "POST /api/compras"],
    "Mis compras": ["GET /api/compras", "POST /api/compras/{id}/cancelar"],
    "Pagos": ["GET /api/pagos/pendientes", "POST /api/pagos/{id}/aprobar"],
    "Sorteo": ["POST /api/sorteos"],
}

__all__ = ["cli_main", "PANTALLAS"]
