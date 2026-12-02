"""Enumeraciones del dominio.

Todas son ``str, Enum`` para que se serialicen directamente a JSON y se
guarden en SQLite como texto legible.
"""

from __future__ import annotations

from enum import Enum


class RolUsuario(str, Enum):
    ADMIN = "ADMIN"
    ORGANIZADOR = "ORGANIZADOR"
    VENDEDOR = "VENDEDOR"
    CLIENTE = "CLIENTE"


class EstadoRifa(str, Enum):
    ACTIVA = "ACTIVA"
    FINALIZADA = "FINALIZADA"
    CANCELADA = "CANCELADA"


class EstadoBoleto(str, Enum):
    DISPONIBLE = "DISPONIBLE"
    APARTADO = "APARTADO"
    PAGADO = "PAGADO"
    VENDIDO = "VENDIDO"
    RECHAZADO = "RECHAZADO"


class EstadoCompra(str, Enum):
    PENDIENTE = "PENDIENTE"
    CONFIRMADA = "CONFIRMADA"
    ANULADA = "ANULADA"


class MetodoPago(str, Enum):
    EFECTIVO = "EFECTIVO"
    TRANSFERENCIA = "TRANSFERENCIA"
    TARJETA = "TARJETA"
    PSE = "PSE"


class EstadoPago(str, Enum):
    PENDIENTE = "PENDIENTE"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"


class EstadoSorteo(str, Enum):
    PENDIENTE = "PENDIENTE"
    REALIZADO = "REALIZADO"
    ANULADO = "ANULADO"


class TipoReporte(str, Enum):
    CUENTAS = "CUENTAS"
    RECAUDACION = "RECAUDACION"
    BOLETOS = "BOLETOS"
