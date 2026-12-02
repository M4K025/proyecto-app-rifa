"""Entidad Compra: agrupa boletos, payment method y total histórico."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from ...errores import Conflicto, ErrorValidacion
from .boleto import Boleto
from .enums import EstadoCompra, MetodoPago


@dataclass
class Compra:
    id: int
    usuario_id: int
    boletos: list[Boleto] = field(default_factory=list)
    metodo_pago: MetodoPago = MetodoPago.EFECTIVO
    estado: EstadoCompra = EstadoCompra.PENDIENTE
    fecha: datetime = field(default_factory=datetime.now)
    total_pagado: float = 0.0

    def calcular_total(self) -> float:
        return sum(b.precio for b in self.boletos)

    @property
    def total(self) -> float:
        """Total cobrado. Si aún no se cobró, se calcula desde los boletos."""
        return self.total_pagado or self.calcular_total()

    def confirmar(self) -> None:
        if not self.boletos:
            raise ErrorValidacion("la compra no tiene boletos")
        if self.estado is EstadoCompra.ANULADA:
            raise Conflicto("no se puede confirmar una compra anulada")
        for boleto in self.boletos:
            boleto.marcar_vendido()
        self.estado = EstadoCompra.CONFIRMADA

    def anular(self) -> None:
        """Anula la compra y libera todos sus boletos (incluidos VENDIDO)."""
        if self.estado is EstadoCompra.ANULADA:
            raise Conflicto("la compra ya está anulada")
        for boleto in self.boletos:
            boleto.liberar()
        self.estado = EstadoCompra.ANULADA
