"""Entidad Boleto: número, precio y máquina de estados."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ...errores import Conflicto, ErrorValidacion
from .enums import EstadoBoleto


@dataclass
class Boleto:
    id: int
    numero: int
    precio: float
    rifa_id: int
    estado: EstadoBoleto = EstadoBoleto.DISPONIBLE
    fecha_apartado: datetime | None = None
    comprador_id: int | None = None
    vendedor_id: int | None = None

    def __post_init__(self) -> None:
        if self.numero < 0:
            raise ErrorValidacion("el número de boleto no puede ser negativo")
        if self.precio <= 0:
            raise ErrorValidacion("el precio del boleto debe ser mayor a 0")

    def reservar(self, comprador_id: int) -> None:
        """DISPONIBLE -> APARTADO. Falla si alguien ya lo reservó."""
        if self.estado is not EstadoBoleto.DISPONIBLE:
            raise Conflicto(f"boleto {self.numero} no disponible ({self.estado.value})")
        self.estado = EstadoBoleto.APARTADO
        self.comprador_id = comprador_id
        self.fecha_apartado = datetime.now()

    def marcar_pagado(self) -> None:
        """APARTADO -> PAGADO, previo al procesamiento del pago."""
        if self.estado is not EstadoBoleto.APARTADO:
            raise Conflicto("solo un boleto apartado puede pasar a pagado")
        self.estado = EstadoBoleto.PAGADO

    def marcar_vendido(self) -> None:
        """APARTADO/PAGADO -> VENDIDO."""
        if self.estado not in (EstadoBoleto.APARTADO, EstadoBoleto.PAGADO):
            raise Conflicto("solo un boleto apartado/pagado se puede vender")
        self.estado = EstadoBoleto.VENDIDO

    def liberar(self) -> None:
        """Cualquier estado -> DISPONIBLE (reversión de una cancelación)."""
        self.estado = EstadoBoleto.DISPONIBLE
        self.comprador_id = None
        self.fecha_apartado = None

    @property
    def esta_vendido(self) -> bool:
        return self.estado is EstadoBoleto.VENDIDO
