"""Servicio Rifa: creación (con boletos y meta), consulta y cierre."""

from __future__ import annotations

from datetime import date

from ...configuracion import META_POR_DEFECTO
from ...errores import Conflicto, ErrorValidacion, NoEncontrado
from ..dominio import Boleto, EstadoRifa, MetaRecaudacion, Rifa


class ServicioRifa:
    def __init__(self, repo_rifas, repo_metas, repo_boletos=None):
        self.rifas = repo_rifas
        self.metas = repo_metas
        self.boletos = repo_boletos

    def crear_rifa(
        self,
        titulo: str,
        precio_boleto: float,
        cantidad_boletos: int,
        objetivo: float = META_POR_DEFECTO,
        **extra: object,
    ) -> tuple[Rifa, MetaRecaudacion]:
        """Crea la rifa, su meta y sus boletos de forma atómica.

        Antes existían dos contratos distintos (este método y
        ``Api.post_rifas``) que generaban boletos por separado. Ahora una rifa
        siempre nace con sus boletos: una sola operación, una sola transacción.
        """
        precio = float(precio_boleto)
        cantidad = int(cantidad_boletos)
        if cantidad <= 0:
            raise ErrorValidacion("la cantidad de boletos debe ser mayor a 0")
        if precio <= 0:
            raise ErrorValidacion("el precio del boleto debe ser mayor a 0")

        fecha_inicio = extra.get("fecha_inicio")
        fecha_fin = extra.get("fecha_fin")
        if isinstance(fecha_inicio, str) and fecha_inicio:
            fecha_inicio = date.fromisoformat(fecha_inicio)
        if isinstance(fecha_fin, str) and fecha_fin:
            fecha_fin = date.fromisoformat(fecha_fin)

        rifa = Rifa(
            id=0,
            titulo=str(titulo).strip(),
            descripcion=str(extra.get("descripcion", "") or ""),
            objetivo=float(objetivo),
            fecha_inicio=fecha_inicio,  # type: ignore[arg-type]
            fecha_fin=fecha_fin,  # type: ignore[arg-type]
            premio_nombre=str(extra.get("premio_nombre", "") or ""),
            premio_usado=bool(extra.get("premio_usado", False)),
        )
        rifa.crear()
        meta = MetaRecaudacion(id=0, rifa_id=0, monto_meta=rifa.objetivo)

        with self.rifas.transaccion():
            rifa = self.rifas.guardar(rifa)
            meta.rifa_id = rifa.id
            meta = self.metas.guardar(meta)
            if self.boletos is not None:
                self.boletos.guardar_muchos(
                    [
                        Boleto(id=0, numero=n, precio=precio, rifa_id=rifa.id)
                        for n in range(cantidad)
                    ]
                )
        return rifa, meta

    def listar_activas(self) -> list[Rifa]:
        return [r for r in self.rifas.listar() if r.estado is EstadoRifa.ACTIVA]

    def listar(self) -> list[Rifa]:
        return self.rifas.listar()

    def obtener(self, rifa_id: int) -> Rifa:
        rifa = self.rifas.obtener(rifa_id)
        if rifa is None:
            raise NoEncontrado(f"rifa {rifa_id} no existe")
        return rifa

    def finalizar(self, rifa_id: int) -> Rifa:
        rifa = self.obtener(rifa_id)
        if rifa.estado is EstadoRifa.FINALIZADA:
            raise Conflicto("la rifa ya está finalizada")
        rifa.finalizar()
        with self.rifas.transaccion():
            return self.rifas.guardar(rifa)
