"""Servicio Pago: consultas y atajo de aprobación.

La aprobación real delega en ``ServicioCompra.confirmar_pago`` para no
duplicar reglas de negocio (abono, boletos y comprobante).
"""

from __future__ import annotations

from ...errores import NoEncontrado
from ..dominio import EstadoPago, Pago


class ServicioPago:
    def __init__(self, repo_pagos, confirmador=None):
        self.repo = repo_pagos
        self.confirmador = confirmador

    def aprobar(self, pago_id: int):
        if self.confirmador is None:
            raise NotImplementedError("configure el confirmador de pagos")
        return self.confirmador(pago_id)

    def rechazar(self, pago_id: int) -> Pago:
        with self.repo.transaccion():
            pago = self.repo.obtener(pago_id)
            if pago is None:
                raise NoEncontrado(f"pago {pago_id} no existe")
            pago.rechazar()
            return self.repo.guardar(pago)

    def pendientes(self) -> list[Pago]:
        return self.repo.buscar_por(estado=EstadoPago.PENDIENTE)

    def obtener(self, pago_id: int) -> Pago:
        pago = self.repo.obtener(pago_id)
        if pago is None:
            raise NoEncontrado(f"pago {pago_id} no existe")
        return pago
