"""Entidad Sorteo: selección verificable del boleto ganador."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime

from ...errores import ErrorValidacion
from .enums import EstadoSorteo


@dataclass
class Sorteo:
    id: int
    rifa_id: int
    fecha_sorteo: datetime = field(default_factory=datetime.now)
    ganador_boleto_id: int | None = None
    estado: EstadoSorteo = EstadoSorteo.REALIZADO
    semilla: int | None = None

    def realizar_sorteo(
        self, boletos_vendidos_ids: list[int], seed: int | None = None
    ) -> int:
        """Elige un ganador. Sin ``seed`` usa entropía del sistema; con
        ``seed`` es reproducible para tests y auditoría."""
        if not boletos_vendidos_ids:
            raise ErrorValidacion("no hay boletos vendidos para sortear")
        rng = random.Random(seed) if seed is not None else random.SystemRandom()
        self.semilla = seed
        self.ganador_boleto_id = rng.choice(boletos_vendidos_ids)
        self.estado = EstadoSorteo.REALIZADO
        self.fecha_sorteo = datetime.now()
        return self.ganador_boleto_id
