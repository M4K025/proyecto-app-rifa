"""Capa ORM: base de datos y repositorios."""

from .base import RepositorioMemoria, RepositorioSQL
from .database import Database
from .repositorios import (
    RepoBoletos,
    RepoComprobantes,
    RepoCompras,
    RepoMetas,
    RepoPagos,
    RepoReportes,
    RepoRifas,
    RepoSorteos,
    RepoUsuarios,
)

__all__ = [
    "Database", "RepositorioMemoria", "RepositorioSQL", "RepoUsuarios",
    "RepoRifas", "RepoBoletos", "RepoCompras", "RepoPagos", "RepoSorteos",
    "RepoMetas", "RepoReportes", "RepoComprobantes", "crear_repositorios_sqlite",
]


def crear_repositorios_sqlite(db: Database) -> dict[str, object]:
    """Construye el grafo de repositorios con sus dependencias inyectadas."""
    usuarios = RepoUsuarios(db)
    rifas = RepoRifas(db)
    boletos = RepoBoletos(db)
    compras = RepoCompras(db, boletos)
    return {
        "usuarios": usuarios,
        "rifas": rifas,
        "boletos": boletos,
        "compras": compras,
        "pagos": RepoPagos(db),
        "sorteos": RepoSorteos(db),
        "metas": RepoMetas(db),
        "reportes": RepoReportes(db),
        "comprobantes": RepoComprobantes(db),
    }
