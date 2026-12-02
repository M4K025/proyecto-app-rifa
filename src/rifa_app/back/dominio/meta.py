"""Entidad MetaRecaudacion: seguimiento del objetivo financiero."""

from __future__ import annotations

from dataclasses import dataclass

from ...configuracion import META_POR_DEFECTO
from ...errores import ErrorValidacion


@dataclass
class MetaRecaudacion:
    id: int
    rifa_id: int
    monto_meta: float = META_POR_DEFECTO
    monto_actual: float = 0.0

    def __post_init__(self) -> None:
        if self.monto_meta <= 0:
            raise ErrorValidacion("la meta debe ser mayor a 0")

    def actualizar_monto(self, valor: float) -> None:
        """Suma un abono. Valor negativo => reembolso."""
        self.monto_actual = max(0.0, self.monto_actual + valor)

    def porcentaje(self) -> float:
        return round(self.monto_actual / self.monto_meta * 100, 2)

    def cumple_meta(self) -> bool:
        return self.monto_actual >= self.monto_meta
