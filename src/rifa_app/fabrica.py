"""Fábrica de dependencias (composition root) dentro del paquete.

Permite tanto ``python src/app.py`` como ``python -m rifa_app`` o una
instalación con pip, sin atajos de ``sys.path``.
"""

from __future__ import annotations

from .api import Api
from .api.contratos import CrearRifaRequest
from .back.servicios import (
    ServicioBoleto,
    ServicioCompra,
    ServicioFinanzas,
    ServicioPago,
    ServicioReporte,
    ServicioRifa,
    ServicioSorteo,
    ServicioUsuario,
)
from .configuracion import (
    CANTIDAD_BOLETOS,
    META_POR_DEFECTO,
    PRECIO_BOLETO,
    RUTA_DB,
    USUARIOS_DEMO,
)
from .orm import Database, RepositorioMemoria, crear_repositorios_sqlite

NOMBRES_REPOS = (
    "usuarios", "rifas", "boletos", "compras", "pagos", "sorteos",
    "metas", "reportes", "comprobantes",
)


def construir_servicios(repos: dict) -> dict[str, object]:
    """Inyecta repositorios en los servicios y devuelve el grafo resultante."""
    compras = ServicioCompra(
        repos["compras"], repos["pagos"], repos["boletos"], repos["rifas"],
        repos["metas"], repos["comprobantes"], repos["usuarios"],
    )
    pagos = ServicioPago(repos["pagos"], confirmador=compras.confirmar_pago)
    return {
        "usuarios": ServicioUsuario(repos["usuarios"]),
        "rifas": ServicioRifa(repos["rifas"], repos["metas"], repos["boletos"]),
        "boletos": ServicioBoleto(repos["boletos"]),
        "compras": compras,
        "pagos": pagos,
        "sorteos": ServicioSorteo(repos["sorteos"], repos["boletos"], repos["rifas"]),
        "finanzas": ServicioFinanzas(
            repos["pagos"], repos["compras"], repos["rifas"], repos["boletos"], repos["comprobantes"]
        ),
        "reportes": ServicioReporte(
            repos["reportes"], repos["rifas"], repos["boletos"], repos["metas"],
            repos["compras"], repos["sorteos"],
        ),
    }


def sembrar_demo(api: Api) -> None:
    """Cuentas de demostración (solo si no existen)."""
    for cuenta in USUARIOS_DEMO:
        if api.get_usuario_por_correo(cuenta["correo"]) is None:
            api.post_usuarios(
                cuenta["nombre"], cuenta["correo"], cuenta["contrasena"], rol=cuenta["rol"]
            )


def sembrar_rifa_demo(api: Api) -> None:
    """Crea la rifa de ejemplo solo si la BD está vacía.

    Así la interfaz nunca abre vacía la primera vez: se ve el tablero completo
    y se puede comprar de inmediato, sin tener que crear una rifa primero.
    """
    if api.get_rifas():
        return
    api.post_rifas(
        CrearRifaRequest(
            "Rifa $2.000.000 en efectivo",
            PRECIO_BOLETO,
            CANTIDAD_BOLETOS,
            META_POR_DEFECTO,
            descripcion="Rifa benéfica. El premio se entrega en efectivo.",
            premio_nombre="$2.000.000 en efectivo",
        )
    )


def crear_api(
    ruta_db: str = RUTA_DB, sembrar: bool = True, sembrar_rifa: bool = False
) -> tuple[Api, Database]:
    """App completa sobre SQLite persistente (o ``:memory:``)."""
    db = Database(ruta_db)
    repos = crear_repositorios_sqlite(db)
    api = Api(construir_servicios(repos))
    if sembrar:
        sembrar_demo(api)
    if sembrar_rifa:
        sembrar_rifa_demo(api)
    return api, db


def crear_api_memoria(sembrar: bool = True) -> tuple[Api, dict]:
    """App sobre repositorios en memoria: misma API, otro adaptador ORM."""
    repos = {nombre: RepositorioMemoria() for nombre in NOMBRES_REPOS}
    api = Api(construir_servicios(repos))
    if sembrar:
        sembrar_demo(api)
    return api, repos
