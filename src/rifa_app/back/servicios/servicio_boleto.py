"""Servicio Boleto: tablero, apartados y liberación."""

from __future__ import annotations

from datetime import datetime, timedelta

from ...configuracion import CANTIDAD_BOLETOS, PRECIO_BOLETO
from ...errores import Conflicto, ErrorValidacion, NoEncontrado
from ..dominio import Boleto, EstadoBoleto

MINUTOS_APARTADO = 30


class ServicioBoleto:
    def __init__(self, repo):
        self.repo = repo

    def generar_boletos(
        self,
        rifa_id: int,
        cantidad: int = CANTIDAD_BOLETOS,
        precio: float = PRECIO_BOLETO,
    ) -> list[Boleto]:
        if cantidad <= 0:
            raise ErrorValidacion("la cantidad debe ser mayor a 0")
        boletos = [
            Boleto(id=0, numero=n, precio=precio, rifa_id=rifa_id)
            for n in range(cantidad)
        ]
        with self.repo.transaccion():
            return self.repo.guardar_muchos(boletos)

    def tablero(self, rifa_id: int, estado: str | None = None) -> list[Boleto]:
        """Devuelve todos los boletos de una rifa (o filtra por estado)."""
        boletos = self.repo.buscar_por(rifa_id=rifa_id)
        if estado:
            try:
                filtro = EstadoBoleto(estado)
            except ValueError as exc:
                raise ErrorValidacion(f"estado inválido: {estado}") from exc
            boletos = [b for b in boletos if b.estado is filtro]
        return sorted(boletos, key=lambda b: b.numero)

    def disponibles(self, rifa_id: int) -> list[Boleto]:
        return [b for b in self.tablero(rifa_id) if b.estado is EstadoBoleto.DISPONIBLE]

    def obtener(self, boleto_id: int) -> Boleto:
        boleto = self.repo.obtener(boleto_id)
        if boleto is None:
            raise NoEncontrado(f"boleto {boleto_id} no existe")
        return boleto

    def apartar(self, boleto_id: int, comprador_id: int) -> Boleto:
        boleto = self.obtener(boleto_id)
        boleto.reservar(comprador_id)
        with self.repo.transaccion():
            return self.repo.guardar(boleto)

    def liberar(self, boleto_id: int) -> Boleto:
        boleto = self.obtener(boleto_id)
        if boleto.estado is not EstadoBoleto.APARTADO:
            raise Conflicto("solo se puede liberar un boleto apartado")
        boleto.liberar()
        with self.repo.transaccion():
            return self.repo.guardar(boleto)

    def liberar_expirados(self, minutos: int = MINUTOS_APARTADO) -> int:
        """Los apartados abandonados vuelven a DISPONIBLE."""
        limite = datetime.now() - timedelta(minutes=minutos)
        liberados = 0
        with self.repo.transaccion():
            for boleto in self.repo.listar():
                if (
                    boleto.estado is EstadoBoleto.APARTADO
                    and boleto.fecha_apartado is not None
                    and boleto.fecha_apartado < limite
                ):
                    boleto.liberar()
                    self.repo.guardar(boleto)
                    liberados += 1
        return liberados
