"""Servicio Compra: orquesta reserva, pago, comprobante y cancelación.

Todas las operaciones que escriben lo hacen dentro de una transacción de la
ORM. Excepto ``confirmar_pago`` (que se usa desde ``comprar``), cada método
público es un límite de transacción: o se guarda todo o se revierte todo.
"""

from __future__ import annotations

import json
import uuid

from ...errores import Conflicto, ErrorValidacion, NoEncontrado
from ..dominio import (
    Compra,
    Comprobante,
    EstadoBoleto,
    EstadoCompra,
    EstadoPago,
    MetodoPago,
    Pago,
)


class ServicioCompra:
    def __init__(
        self,
        repo_compras,
        repo_pagos,
        repo_boletos,
        repo_rifas,
        repo_metas,
        repo_comprobantes,
        repo_usuarios=None,
    ):
        self.compras = repo_compras
        self.pagos = repo_pagos
        self.boletos = repo_boletos
        self.rifas = repo_rifas
        self.metas = repo_metas
        self.comprobantes = repo_comprobantes
        self.usuarios = repo_usuarios

    # ------------------------------------------------------------------ compra
    def comprar(
        self,
        usuario_id: int,
        boleto_ids: list[int],
        metodo: MetodoPago = MetodoPago.EFECTIVO,
        auto_aprobar: bool = True,
    ) -> tuple[Compra, Pago, Comprobante | None]:
        """Compra boletos. Con ``auto_aprobar`` hace todo el flujo de una vez;
        si es False deja el pago PENDIENTE para aprobarlo después."""
        if not boleto_ids:
            raise ErrorValidacion("debe elegir al menos un boleto")
        ids = [int(i) for i in boleto_ids]
        if len(ids) != len(set(ids)):
            raise ErrorValidacion("hay boletos repetidos en la compra")
        if self.usuarios is not None and self.usuarios.obtener(usuario_id) is None:
            raise NoEncontrado(f"usuario {usuario_id} no existe")
        if isinstance(metodo, str):
            try:
                metodo = MetodoPago(metodo)
            except ValueError as exc:
                raise ErrorValidacion(f"método de pago inválido: {metodo}") from exc

        with self.compras.transaccion():
            boletos = []
            for boleto_id in ids:
                boleto = self.boletos.obtener(boleto_id)
                if boleto is None:
                    raise NoEncontrado(f"boleto {boleto_id} no existe")
                if boleto.estado in (EstadoBoleto.VENDIDO, EstadoBoleto.RECHAZADO):
                    raise Conflicto(f"boleto {boleto.numero} ya vendido")
                if (
                    boleto.estado is EstadoBoleto.APARTADO
                    and boleto.comprador_id not in (None, usuario_id)
                ):
                    raise Conflicto(f"boleto {boleto.numero} está apartado por otro usuario")
                if boleto.estado is EstadoBoleto.DISPONIBLE:
                    boleto.reservar(usuario_id)
                    self.boletos.guardar(boleto)
                boletos.append(boleto)

            rifa_ids = {b.rifa_id for b in boletos}
            if len(rifa_ids) != 1:
                raise ErrorValidacion("todos los boletos deben ser de la misma rifa")

            compra = Compra(
                id=0,
                usuario_id=usuario_id,
                boletos=boletos,
                metodo_pago=metodo,
                estado=EstadoCompra.PENDIENTE,
            )
            compra.total_pagado = compra.calcular_total()
            compra = self.compras.guardar(compra)

            pago = Pago(
                id=0,
                compra_id=compra.id,
                monto=compra.total_pagado,
                referencia=f"REF-{uuid.uuid4().hex[:12].upper()}",
            )
            pago = self.pagos.guardar(pago)

            comprobante = None
            if auto_aprobar:
                compra, pago, comprobante = self.confirmar_pago(pago.id)
            return compra, pago, comprobante

    def comprar_un_boleto(
        self,
        usuario_id: int,
        boleto_id: int,
        metodo: MetodoPago = MetodoPago.EFECTIVO,
    ) -> tuple[Compra, Pago, Comprobante | None]:
        """Atajo: comprar exactamente un boleto con pago aprobado + recibo."""
        return self.comprar(usuario_id, [boleto_id], metodo, auto_aprobar=True)

    # ------------------------------------------------------------------- pago
    def confirmar_pago(self, pago_id: int) -> tuple[Compra, Pago, Comprobante]:
        """PENDIENTE -> APROBADO: marca boletos vendidos, abona la rifa y
        emite el comprobante. Operación atómica."""
        with self.pagos.transaccion():
            pago = self.pagos.obtener(pago_id)
            if pago is None:
                raise NoEncontrado(f"pago {pago_id} no existe")
            if pago.estado is not EstadoPago.PENDIENTE:
                raise Conflicto(f"pago ya {pago.estado.value}")
            compra = self.compras.obtener(pago.compra_id)
            if compra is None:
                raise NoEncontrado(f"compra {pago.compra_id} no existe")
            if compra.estado is EstadoCompra.ANULADA:
                raise Conflicto("no se puede cobrar una compra anulada")

            pago.aprobar()
            compra.total_pagado = pago.monto
            compra.confirmar()
            self.pagos.guardar(pago)
            self.compras.guardar(compra)
            for boleto in compra.boletos:
                self.boletos.guardar(boleto)

            nombre_comprador = ""
            if self.usuarios is not None:
                usuario = self.usuarios.obtener(compra.usuario_id)
                nombre_comprador = usuario.nombre if usuario else ""
            rifa = self.rifas.obtener(compra.boletos[0].rifa_id) if compra.boletos else None
            if rifa is not None:
                rifa.abonar(pago.monto)
                self.rifas.guardar(rifa)
                for meta in self.metas.buscar_por(rifa_id=rifa.id):
                    meta.actualizar_monto(pago.monto)
                    self.metas.guardar(meta)

            comprobante = Comprobante(
                id=0,
                compra_id=compra.id,
                codigo_qr=f"QR-{compra.id}-{uuid.uuid4().hex[:8].upper()}",
                total=float(pago.monto),
                moneda="COP",
                rifa_titulo=rifa.titulo if rifa else "",
                emitido_a=nombre_comprador,
                metodo_pago=compra.metodo_pago.value,
                pago_id=pago.id,
                boletos_json=json.dumps(
                    [
                        {"id": b.id, "numero": b.numero, "precio": b.precio, "rifa_id": b.rifa_id}
                        for b in compra.boletos
                    ],
                    ensure_ascii=False,
                ),
            )
            comprobante = self.comprobantes.guardar(comprobante)
            comprobante.numero = f"R-{comprobante.id:06d}"
            comprobante = self.comprobantes.guardar(comprobante)
            return compra, pago, comprobante

    def rechazar_pago(self, pago_id: int) -> tuple[Compra, Pago]:
        """Rechaza un pago y libera los boletos reservados."""
        with self.pagos.transaccion():
            pago = self.pagos.obtener(pago_id)
            if pago is None:
                raise NoEncontrado(f"pago {pago_id} no existe")
            pago.rechazar()
            compra = self.compras.obtener(pago.compra_id)
            if compra is None:
                raise NoEncontrado(f"compra {pago.compra_id} no existe")
            compra.anular()
            self.pagos.guardar(pago)
            self.compras.guardar(compra)
            for boleto in compra.boletos:
                self.boletos.guardar(boleto)
            return compra, pago

    def pendientes(self) -> list[Pago]:
        return self.pagos.buscar_por(estado=EstadoPago.PENDIENTE)

    def obtener(self, compra_id: int) -> Compra:
        compra = self.compras.obtener(compra_id)
        if compra is None:
            raise NoEncontrado(f"compra {compra_id} no existe")
        return compra

    def listar(self) -> list[Compra]:
        return self.compras.listar()

    def listar_comprobantes(self) -> list[Comprobante]:
        return self.comprobantes.listar()

    def obtener_comprobante(self, comprobante_id: int) -> Comprobante:
        comprobante = self.comprobantes.obtener(comprobante_id)
        if comprobante is None:
            raise NoEncontrado(f"comprobante {comprobante_id} no existe")
        return comprobante

    # -------------------------------------------------------------- cancelar
    def cancelar(self, compra_id: int) -> Compra:
        """Anula compra, libera boletos, revierte pago/monto y comprobante."""
        with self.compras.transaccion():
            compra = self.compras.obtener(compra_id)
            if compra is None:
                raise NoEncontrado(f"compra {compra_id} no existe")
            if compra.estado is EstadoCompra.ANULADA:
                raise Conflicto("la compra ya está anulada")
            estaba_confirmada = compra.estado is EstadoCompra.CONFIRMADA
            monto = compra.total
            compra.anular()
            self.compras.guardar(compra)
            for boleto in compra.boletos:
                self.boletos.guardar(boleto)

            for pago in self.pagos.buscar_por(compra_id=compra_id):
                if pago.estado in (EstadoPago.PENDIENTE, EstadoPago.APROBADO):
                    pago.rechazar()
                    self.pagos.guardar(pago)
                if estaba_confirmada:
                    rifa = self.rifas.obtener(compra.boletos[0].rifa_id)
                    if rifa is not None:
                        rifa.reembolsar(monto)
                        self.rifas.guardar(rifa)
                        for meta in self.metas.buscar_por(rifa_id=rifa.id):
                            meta.actualizar_monto(-monto)
                            self.metas.guardar(meta)

            for comprobante in self.comprobantes.buscar_por(compra_id=compra_id):
                comprobante.anulado = True
                self.comprobantes.guardar(comprobante)
            return compra
