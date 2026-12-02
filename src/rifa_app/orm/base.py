"""Repositorios base: una sola implementación de CRUD para todas las tablas.

Antes había 9 clases con el mismo código repetido y filtros que solo usaban el
primer argumento (además de interpolar claves en SQL). Aquí la lógica común está
centralizada y las claves de filtro se validan contra una whitelist, por lo que
no existe inyección SQL por nombre de columna.
"""

from __future__ import annotations

from contextlib import nullcontext
from datetime import date, datetime
from enum import Enum
from typing import Any, Generic, Iterator, TypeVar

T = TypeVar("T")


def valor(x: Any) -> Any:
    """Normaliza Enum/datetime/bool a tipos SQLite."""
    if isinstance(x, Enum):
        return x.value
    if isinstance(x, (datetime, date)):
        return x.isoformat()
    if isinstance(x, bool):
        return int(x)
    return x


def fecha_dt(texto: str | None) -> datetime | None:
    if not texto:
        return None
    try:
        return datetime.fromisoformat(texto)
    except (ValueError, TypeError):
        return None


def fecha(texto: str | None) -> date | None:
    if not texto:
        return None
    try:
        return date.fromisoformat(texto)
    except (ValueError, TypeError):
        return None


class RepositorioMemoria(Generic[T]):
    """Repositorio en memoria, interchangeable con el de SQLite."""

    def __init__(self) -> None:
        self._datos: dict[int, T] = {}
        self._seq = 1

    def transaccion(self) -> Iterator[Any]:
        return nullcontext(self)

    def guardar(self, obj: T) -> T:
        ident = getattr(obj, "id", None)
        if not ident:
            obj.id = self._seq  # type: ignore[attr-defined]
        self._seq = max(self._seq, int(obj.id) + 1)  # type: ignore[attr-defined]
        self._datos[obj.id] = obj  # type: ignore[attr-defined]
        return obj

    def guardar_muchos(self, objetos: list[T]) -> list[T]:
        return [self.guardar(obj) for obj in objetos]

    def obtener(self, obj_id: int) -> T | None:
        return self._datos.get(obj_id)

    def listar(self) -> list[T]:
        return list(self._datos.values())

    def buscar_por(self, **filtros: Any) -> list[T]:
        return [
            obj
            for obj in self._datos.values()
            if all(valor(getattr(obj, k, None)) == valor(v) for k, v in filtros.items())
        ]

    def eliminar(self, obj_id: int) -> None:
        self._datos.pop(obj_id, None)


class RepositorioSQL(Generic[T]):
    """CRUD genérico sobre SQLite. Las subclases solo mapean filas a entidades."""

    tabla: str = ""
    columnas: tuple[str, ...] = ()
    permitidos: frozenset[str] = frozenset()

    def __init__(self, db) -> None:
        if not self.tabla or not self.columnas:
            raise TypeError(f"{type(self).__name__} debe definir tabla y columnas")
        self.db = db

    def transaccion(self):
        return self.db.transaccion()

    # -- escritura -----------------------------------------------------------
    def valores(self, obj: T) -> tuple[Any, ...]:
        return tuple(valor(getattr(obj, col)) for col in self.columnas)

    def guardar(self, obj: T) -> T:
        vals = self.valores(obj)
        if getattr(obj, "id", None):
            asignaciones = ",".join(f"{col}=?" for col in self.columnas)
            self.db.execute(
                f"UPDATE {self.tabla} SET {asignaciones} WHERE id=?", (*vals, obj.id)
            )
        else:
            marcadores = ",".join("?" for _ in self.columnas)
            cols = ",".join(self.columnas)
            cur = self.db.execute(
                f"INSERT INTO {self.tabla}({cols}) VALUES({marcadores})", vals
            )
            obj.id = cur.lastrowid  # type: ignore[attr-defined]
        return obj

    def guardar_muchos(self, objetos: list[T]) -> list[T]:
        return [self.guardar(obj) for obj in objetos]

    def eliminar(self, obj_id: int) -> None:
        self.db.execute(f"DELETE FROM {self.tabla} WHERE id=?", (obj_id,))

    # -- lectura -------------------------------------------------------------
    def obtener(self, obj_id: int) -> T | None:
        filas = self.db.query(f"SELECT * FROM {self.tabla} WHERE id=?", (obj_id,))
        return self._map(filas[0]) if filas else None

    def listar(self) -> list[T]:
        return [self._map(fila) for fila in self.db.query(f"SELECT * FROM {self.tabla}")]

    def buscar_por(self, **filtros: Any) -> list[T]:
        for clave in filtros:
            if clave not in self.permitidos:
                raise ValueError(
                    f"filtro '{clave}' no permitido en {self.tabla}; "
                    f"válidos: {sorted(self.permitidos)}"
                )
        if not filtros:
            return self.listar()
        where = " AND ".join(f"{clave}=?" for clave in filtros)
        vals = tuple(valor(v) for v in filtros.values())
        filas = self.db.query(f"SELECT * FROM {self.tabla} WHERE {where}", vals)
        return [self._map(fila) for fila in filas]

    def _map(self, fila: Any) -> T:  # pragma: no cover - implementado por subclase
        raise NotImplementedError
