"""Servicio Reporte: construye el resumen a partir del estado persistido."""

from __future__ import annotations

from ...errores import NoEncontrado
from ..dominio import EstadoBoleto, Reporte, TipoReporte


class ServicioReporte:
    def __init__(self, repo_reportes, repo_rifas, repo_boletos, repo_metas, repo_compras, repo_sorteos):
        self.reportes = repo_reportes
        self.rifas = repo_rifas
        self.boletos = repo_boletos
        self.metas = repo_metas
        self.compras = repo_compras
        self.sorteos = repo_sorteos

    def generar(self, rifa_id: int, tipo: TipoReporte = TipoReporte.RECAUDACION) -> Reporte:
        rifa = self.rifas.obtener(rifa_id)
        if rifa is None:
            raise NoEncontrado(f"rifa {rifa_id} no existe")
        if isinstance(tipo, str):
            tipo = TipoReporte(tipo)

        boletos = self.boletos.buscar_por(rifa_id=rifa_id)
        meta = next(iter(self.metas.buscar_por(rifa_id=rifa_id)), None)
        sorteo = next(iter(self.sorteos.buscar_por(rifa_id=rifa_id)), None)
        resumen: dict[str, object] = {
            "rifa_id": rifa.id,
            "titulo": rifa.titulo,
            "estado": rifa.estado.value,
            "objetivo": rifa.objetivo,
            "recaudado": rifa.monto_recaudado,
            "porcentaje_meta": meta.porcentaje() if meta else 0.0,
            "meta_cumplida": rifa.verificar_meta(),
            "boletos_totales": len(boletos),
            "vendidos": sum(b.estado is EstadoBoleto.VENDIDO for b in boletos),
            "apartados": sum(b.estado is EstadoBoleto.APARTADO for b in boletos),
            "disponibles": sum(b.estado is EstadoBoleto.DISPONIBLE for b in boletos),
            "compras": len(
                [c for c in self.compras.listar() if any(b.rifa_id == rifa_id for b in c.boletos)]
            ),
            "ganador_boleto_id": sorteo.ganador_boleto_id if sorteo else None,
        }
        reporte = Reporte(id=0, rifa_id=rifa_id, tipo=tipo)
        reporte.generar(resumen)
        with self.reportes.transaccion():
            return self.reportes.guardar(reporte)

    def listar(self, rifa_id: int | None = None) -> list[Reporte]:
        if rifa_id is None:
            return self.reportes.listar()
        return self.reportes.buscar_por(rifa_id=rifa_id)
