"""Conexión SQLite y esquema con integridad referencial.

La clase expone ``transaccion()``: todas las escrituran de los servicios ocurren
dentro de un ``BEGIN IMMEDIATE`` (o un SAVEPOINT si están anidadas), de modo que
una compra no puede quedar a medias. El ``RLock`` hace segura una única
conexión compartida por el servidor HTTP multi-hilo.
"""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from typing import Iterator

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    correo TEXT NOT NULL UNIQUE,
    telefono TEXT NOT NULL DEFAULT '',
    documento TEXT NOT NULL DEFAULT '',
    rol TEXT NOT NULL DEFAULT 'CLIENTE',
    contrasena_hash TEXT NOT NULL DEFAULT '',
    activo INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS rifas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    descripcion TEXT NOT NULL DEFAULT '',
    objetivo REAL NOT NULL CHECK (objetivo > 0),
    monto_recaudado REAL NOT NULL DEFAULT 0 CHECK (monto_recaudado >= 0),
    fecha_inicio TEXT,
    fecha_fin TEXT,
    estado TEXT NOT NULL DEFAULT 'ACTIVA',
    premio_nombre TEXT NOT NULL DEFAULT '',
    premio_usado INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS boletos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    numero INTEGER NOT NULL CHECK (numero >= 0),
    precio REAL NOT NULL CHECK (precio > 0),
    rifa_id INTEGER NOT NULL REFERENCES rifas(id) ON DELETE CASCADE,
    estado TEXT NOT NULL DEFAULT 'DISPONIBLE',
    fecha_apartado TEXT,
    comprador_id INTEGER REFERENCES usuarios(id),
    vendedor_id INTEGER REFERENCES usuarios(id),
    UNIQUE (rifa_id, numero)
);

CREATE TABLE IF NOT EXISTS compras (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    metodo_pago TEXT NOT NULL DEFAULT 'EFECTIVO',
    estado TEXT NOT NULL DEFAULT 'PENDIENTE',
    fecha TEXT NOT NULL,
    total_pagado REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS compra_boletos (
    compra_id INTEGER NOT NULL REFERENCES compras(id) ON DELETE CASCADE,
    boleto_id INTEGER NOT NULL REFERENCES boletos(id),
    PRIMARY KEY (compra_id, boleto_id)
);

CREATE TABLE IF NOT EXISTS pagos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    compra_id INTEGER NOT NULL REFERENCES compras(id) ON DELETE CASCADE,
    monto REAL NOT NULL CHECK (monto > 0),
    referencia TEXT NOT NULL DEFAULT '',
    estado TEXT NOT NULL DEFAULT 'PENDIENTE',
    fecha TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sorteos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rifa_id INTEGER NOT NULL UNIQUE REFERENCES rifas(id) ON DELETE CASCADE,
    fecha_sorteo TEXT NOT NULL,
    ganador_boleto_id INTEGER REFERENCES boletos(id),
    estado TEXT NOT NULL DEFAULT 'REALIZADO',
    semilla INTEGER
);

CREATE TABLE IF NOT EXISTS metas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rifa_id INTEGER NOT NULL REFERENCES rifas(id) ON DELETE CASCADE,
    monto_meta REAL NOT NULL CHECK (monto_meta > 0),
    monto_actual REAL NOT NULL DEFAULT 0 CHECK (monto_actual >= 0)
);

CREATE TABLE IF NOT EXISTS reportes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rifa_id INTEGER NOT NULL REFERENCES rifas(id) ON DELETE CASCADE,
    tipo TEXT NOT NULL DEFAULT 'RECAUDACION',
    fecha_generacion TEXT NOT NULL,
    contenido TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS comprobantes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    compra_id INTEGER NOT NULL REFERENCES compras(id) ON DELETE CASCADE,
    codigo_qr TEXT NOT NULL DEFAULT '',
    fecha_emision TEXT NOT NULL,
    anulado INTEGER NOT NULL DEFAULT 0,
    numero TEXT NOT NULL DEFAULT '',
    total REAL NOT NULL DEFAULT 0,
    moneda TEXT NOT NULL DEFAULT 'COP',
    rifa_titulo TEXT NOT NULL DEFAULT '',
    emitido_a TEXT NOT NULL DEFAULT '',
    metodo_pago TEXT NOT NULL DEFAULT '',
    boletos_json TEXT NOT NULL DEFAULT '',
    pago_id INTEGER REFERENCES pagos(id)
);

CREATE INDEX IF NOT EXISTS idx_boletos_rifa ON boletos(rifa_id, numero);
CREATE INDEX IF NOT EXISTS idx_boletos_estado ON boletos(estado);
CREATE INDEX IF NOT EXISTS idx_compras_usuario ON compras(usuario_id);
CREATE INDEX IF NOT EXISTS idx_pagos_estado ON pagos(estado);
CREATE INDEX IF NOT EXISTS idx_reportes_rifa ON reportes(rifa_id);
"""


class Database:
    """Acceso a SQLite con consultas parametrizadas y transacciones."""

    def __init__(self, ruta: str = "rifa.db") -> None:
        self.ruta = ruta
        self.conn = sqlite3.connect(ruta, check_same_thread=False, isolation_level=None)
        self.conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self._savepoint_seq = 0
        with self._lock:
            self.conn.executescript(SCHEMA)
            try:
                self.conn.execute("PRAGMA journal_mode=WAL")
            except sqlite3.DatabaseError:
                pass  # :memory: no admite WAL
            self._migrar()

    def _migrar(self) -> None:
        """Añade columnas nuevas en BD existentes (compatibilidad hacia atrás)."""
        nuevas = {
            "numero": "TEXT NOT NULL DEFAULT ''",
            "total": "REAL NOT NULL DEFAULT 0",
            "moneda": "TEXT NOT NULL DEFAULT 'COP'",
            "rifa_titulo": "TEXT NOT NULL DEFAULT ''",
            "emitido_a": "TEXT NOT NULL DEFAULT ''",
            "metodo_pago": "TEXT NOT NULL DEFAULT ''",
            "boletos_json": "TEXT NOT NULL DEFAULT ''",
            "pago_id": "INTEGER REFERENCES pagos(id)",
        }
        columnas = {fila["name"] for fila in self.conn.execute("PRAGMA table_info(comprobantes)")}
        for nombre, ddl in nuevas.items():
            if nombre not in columnas:
                self.conn.execute(f"ALTER TABLE comprobantes ADD COLUMN {nombre} {ddl}")

    @contextmanager
    def transaccion(self) -> Iterator["Database"]:
        """Transacción atómica; los niveles anidados usan SAVEPOINT."""
        with self._lock:
            if self.conn.in_transaction:
                nombre = f"sp_rifa_{self._savepoint_seq}"
                self._savepoint_seq += 1
                self.conn.execute(f"SAVEPOINT {nombre}")
                try:
                    yield self
                except BaseException:
                    self.conn.execute(f"ROLLBACK TO {nombre}")
                    self.conn.execute(f"RELEASE {nombre}")
                    raise
                else:
                    self.conn.execute(f"RELEASE {nombre}")
            else:
                self.conn.execute("BEGIN IMMEDIATE")
                try:
                    yield self
                except BaseException:
                    self.conn.rollback()
                    raise
                else:
                    self.conn.commit()

    def execute(self, sql: str, params: tuple | list = ()) -> sqlite3.Cursor:
        with self._lock:
            return self.conn.execute(sql, tuple(params))

    def query(self, sql: str, params: tuple | list = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self.conn.execute(sql, tuple(params)).fetchall()

    def close(self) -> None:
        with self._lock:
            self.conn.close()
