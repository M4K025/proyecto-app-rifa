"""Servicio Sorteo: sorteo único, verificable y sobre boletos vendidos."""

from __future__ import annotations

from ..dominio import EstadoBoleto, Sorteo


class ServicioSorteo:
    def __init__(self, repo_sorteos, repo_boletos, repo_rifas):
        self.sorteos = repo_sorteos
        self.boletos = repo_boletos
        self.rifas = repo_rifas

    def realizar(self, rifa_id: int, seed: int | None = None) -> Sorteo:
        """Elige ganador entre VENDIDO/PAGADO, cierra la rifa y evita
        redraws: una rifa solo puede sortearse una vez."""
        with self.sorteos.transaccion():
            if self.sorteos.buscar_por(rifa_id=rifa_id):
                raise ValueError("esta rifa ya tiene un sorteo realizado")
            rifa = self.rifas.obtener(rifa_id)
            if rifa is None:
                raise ValueError(f"rifa {rifa_id} no existe")
            vendidos = [
                b.id
                for b in self.boletos.buscar_por(rifa_id=rifa_id)
                if b.estado in (EstadoBoleto.VENDIDO, EstadoBoleto.PAGADO)
            ]
            sorteo = Sorteo(id=0, rifa_id=rifa_id)
            sorteo.realizar_sorteo(vendidos, seed=seed)
            sorteo = self.sorteos.guardar(sorteo)
            rifa.finalizar()
            self.rifas.guardar(rifa)
            return sorteo

    def obtener(self, sorteo_id: int) -> Sorteo | None:
        return self.sorteos.obtener(sorteo_id)

    def de_rifa(self, rifa_id: int) -> Sorteo | None:
        resultados = self.sorteos.buscar_por(rifa_id=rifa_id)
        return resultados[0] if resultados else None
