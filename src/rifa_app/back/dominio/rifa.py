"""Entidad Rifa: datos de la rifa y reglas puras de recaudación."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ...configuracion import META_POR_DEFECTO
from ...errores import ErrorValidacion
from .enums import EstadoRifa


@dataclass
class Rifa:
    id: int
    titulo: str
    descripcion: str = ""
    objetivo: float = META_POR_DEFECTO
    monto_recaudado: float = 0.0
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    estado: EstadoRifa = EstadoRifa.ACTIVA
    premio_nombre: str = ""
    premio_usado: bool = False

    def crear(self) -> None:
        """Valida la rifa antes de persistirla."""
        if not self.titulo.strip():
            raise ErrorValidacion("el título es obligatorio")
        if self.objetivo <= 0:
            raise ErrorValidacion("el objetivo debe ser mayor a 0")
        if self.monto_recaudado < 0:
            raise ErrorValidacion("el monto recaudado no puede ser negativo")
        self.estado = EstadoRifa.ACTIVA

    def actualizar(self, **cambios: object) -> None:
        permitidos = {
            "titulo", "descripcion", "objetivo", "fecha_inicio",
            "fecha_fin", "premio_nombre", "premio_usado",
        }
        desconocidos = set(cambios) - permitidos
        if desconocidos:
            raise ErrorValidacion(f"campos no actualizables: {sorted(desconocidos)}")
        for clave, valor in cambios.items():
            setattr(self, clave, valor)
        if self.objetivo <= 0:
            raise ErrorValidacion("el objetivo debe ser mayor a 0")

    def verificar_meta(self) -> bool:
        return self.monto_recaudado >= self.objetivo

    def abonar(self, valor: float) -> None:
        if valor <= 0:
            raise ErrorValidacion("el abono debe ser mayor a 0")
        self.monto_recaudado += valor

    def reembolsar(self, valor: float) -> None:
        if valor <= 0:
            raise ErrorValidacion("el reembolso debe ser mayor a 0")
        self.monto_recaudado = max(0.0, self.monto_recaudado - valor)

    def finalizar(self) -> None:
        if self.estado == EstadoRifa.CANCELADA:
            raise ErrorValidacion("no se puede finalizar una rifa cancelada")
        self.estado = EstadoRifa.FINALIZADA
