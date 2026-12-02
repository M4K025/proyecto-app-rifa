"""Entidad Pago: intento de cobro asociado a una compra."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from ...errores import Conflicto, ErrorValidacion
from .enums import EstadoPago


@dataclass
class Pago:
    id: int
    compra_id: int
    monto: float
    referencia: str = ""
    estado: EstadoPago = EstadoPago.PENDIENTE
    fecha: datetime = field(default_factory=datetime.now)

    def __post_init__(self) -> None:
        if self.monto <= 0:
            raise ErrorValidacion("el monto del pago debe ser mayor a 0")

    def aprobar(self) -> None:
        if self.estado is not EstadoPago.PENDIENTE:
            raise Conflicto(f"pago ya {self.estado.value}")
        self.estado = EstadoPago.APROBADO

    def rechazar(self) -> None:
        """Rechaza un pago pendiente o revierte uno aprobado (reembolso)."""
        if self.estado not in (EstadoPago.PENDIENTE, EstadoPago.APROBADO):
            raise Conflicto(f"pago ya {self.estado.value}")
        self.estado = EstadoPago.RECHAZADO
