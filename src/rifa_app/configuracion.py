"""Constantes de negocio y configuración de la aplicación.

Centralizar los "números mágicos" permite cambiar la rifa en un solo lugar y
que el dominio, los servicios, la API, el CLI y el frontend web compartan la
misma verdad.
"""

from __future__ import annotations

from pathlib import Path

# --- Negocio ---------------------------------------------------------------
META_POR_DEFECTO: float = 2_000_000.0
PRECIO_BOLETO: float = 50_000.0
CANTIDAD_BOLETOS: int = 40

# --- Persistencia -----------------------------------------------------------
RUTA_DB: str = "rifa.db"

# --- Servidor HTTP ----------------------------------------------------------
HOST: str = "127.0.0.1"
PUERTO: int = 8000
ORIGENES_PERMITIDOS: str = "*"  # cambiar por un origen concreto en producción

# --- Rutas de archivos estáticos --------------------------------------------
RUTA_WEB: Path = Path(__file__).resolve().parent / "frontend" / "web"
ARCHIVOS_PUBLICOS: frozenset[str] = frozenset(
    {"index.html", "styles.css", "app.js", "favicon.svg"}
)

# --- Seguridad -------------------------------------------------------------
# Solo para la demo: cuentas sembradas en la primera ejecución.
USUARIOS_DEMO: tuple[dict[str, str], ...] = (
    {
        "nombre": "Organizador demo",
        "correo": "organizador@rifa.test",
        "contrasena": "rifa2026",
        "rol": "ORGANIZADOR",
    },
    {
        "nombre": "Cliente demo",
        "correo": "cliente@rifa.test",
        "contrasena": "rifa2026",
        "rol": "CLIENTE",
    },
)
TOKEN_DURACION_HORAS: int = 24 * 7
SECRETO_SESION: str = "rifa-app-demo-cambiar-en-produccion"
