"""Fachada Api: único punto de entrada permitido desde el FRONTEND.

La API valida/normaliza y delega a los servicios. No conoce SQL, no accede a
repositorios y no contiene reglas de negocio: mantiene el contrato de las
4 capas.
"""

from __future__ import annotations

from typing import Any

from ..back.dominio import TipoReporte
from .contratos import (
    ApartarRequest,
    ComprarRequest,
    CrearRifaRequest,
    LoginRequest,
    RegistrarRequest,
)


class Api:
    def __init__(self, servicios: dict[str, Any] | None = None, **servicios_kw: Any) -> None:
        s = dict(servicios or {})
        s.update(servicios_kw)
        requeridos = (
            "usuarios", "rifas", "boletos", "compras", "pagos", "sorteos", "reportes"
        )
        faltan = [nombre for nombre in requeridos if nombre not in s]
        if faltan:
            raise ValueError(f"faltan servicios en la Api: {faltan}")
        self.servicios = s

    # -- usuarios ------------------------------------------------------------
    def post_usuarios(self, nombre: str, correo: str, contrasena: str | None = None, **extra):
        return self.servicios["usuarios"].registrar(nombre, correo, contrasena, **extra)

    def registrar(self, req: RegistrarRequest):
        return self.post_usuarios(
            req.nombre, req.correo, req.contrasena,
            rol=req.rol, telefono=req.telefono, documento=req.documento,
        )

    def login(self, req: LoginRequest):
        return self.servicios["usuarios"].autenticar(req.correo, req.contrasena)

    def get_usuario(self, usuario_id: int):
        return self.servicios["usuarios"].obtener(usuario_id)

    def get_usuario_por_correo(self, correo: str):
        return self.servicios["usuarios"].buscar_por_correo(correo)

    def get_usuarios(self):
        return self.servicios["usuarios"].listar()

    # -- rifas ----------------------------------------------------------------
    def post_rifas(self, req: CrearRifaRequest):
        return self.servicios["rifas"].crear_rifa(
            req.titulo,
            req.precio_boleto,
            req.cantidad_boletos,
            objetivo=req.objetivo,
            descripcion=req.descripcion,
            premio_nombre=req.premio_nombre,
            fecha_inicio=req.fecha_inicio,
            fecha_fin=req.fecha_fin,
        )

    def get_rifas(self):
        return self.servicios["rifas"].listar()

    def get_rifa(self, rifa_id: int):
        return self.servicios["rifas"].obtener(rifa_id)

    # -- boletos --------------------------------------------------------------
    def get_tablero(self, rifa_id: int, estado: str | None = None):
        return self.servicios["boletos"].tablero(rifa_id, estado)

    def post_apartar(self, req: ApartarRequest):
        return self.servicios["boletos"].apartar(req.boleto_id, req.comprador_id)

    def post_liberar(self, boleto_id: int):
        return self.servicios["boletos"].liberar(boleto_id)

    # -- compras y pagos ------------------------------------------------------
    def post_compras(self, req: ComprarRequest):
        return self.servicios["compras"].comprar(
            req.usuario_id, req.boleto_ids, req.metodo, req.auto_aprobar
        )

    def get_compras(self):
        return self.servicios["compras"].listar()

    def post_compras_cancelar(self, compra_id: int):
        return self.servicios["compras"].cancelar(compra_id)

    def comprar_un_boleto(self, usuario_id: int, boleto_id: int, metodo=None, ):
        from ..back.dominio import MetodoPago
        metodo = metodo or MetodoPago.EFECTIVO
        if isinstance(metodo, str):
            metodo = MetodoPago(metodo)
        return self.servicios["compras"].comprar_un_boleto(usuario_id, boleto_id, metodo)

    def get_pagos_pendientes(self):
        return self.servicios["pagos"].pendientes()

    def post_pago_aprobar(self, pago_id: int):
        return self.servicios["pagos"].aprobar(pago_id)

    def post_pago_rechazar(self, pago_id: int):
        return self.servicios["compras"].rechazar_pago(pago_id)

    # -- sorteo y reportes ----------------------------------------------------
    def post_sorteo(self, rifa_id: int, seed: int | None = None):
        return self.servicios["sorteos"].realizar(rifa_id, seed)

    def get_sorteo(self, rifa_id: int):
        return self.servicios["sorteos"].de_rifa(rifa_id)

    def get_reporte(self, rifa_id: int, tipo: str = "RECAUDACION"):
        return self.servicios["reportes"].generar(rifa_id, TipoReporte(tipo))

    def get_reportes(self, rifa_id: int | None = None):
        return self.servicios["reportes"].listar(rifa_id)

    # -- ingresos reales y recibos -------------------------------------------
    def get_ingresos(self, rifa_id: int | None = None):
        return self.servicios["finanzas"].resumen(rifa_id)

    def get_movimientos_pago(self, rifa_id: int | None = None, estado: str | None = None):
        from ..back.dominio import EstadoPago
        return self.servicios["finanzas"].listar_pagos(
            rifa_id, EstadoPago(estado) if estado else None
        )

    def get_ingresos_csv(self, rifa_id: int | None = None) -> str:
        return self.servicios["finanzas"].exportar_csv(rifa_id)

    def get_comprobantes(self):
        return self.servicios["compras"].listar_comprobantes()

    def get_comprobante(self, comprobante_id: int):
        return self.servicios["compras"].obtener_comprobante(comprobante_id)
