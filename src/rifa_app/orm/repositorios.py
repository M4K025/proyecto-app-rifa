"""Repositorios SQLite: fila <-> objeto, sin reglas de negocio.

Todos heredan el CRUD de ``RepositorioSQL``. Solo ``RepoCompras`` lo extiende
para manejar la tabla de unión con sus boletos.
"""

from __future__ import annotations

from datetime import datetime

from ..back.dominio import (
    Boleto,
    Compra,
    Comprobante,
    MetaRecaudacion,
    Pago,
    Reporte,
    Rifa,
    Sorteo,
    Usuario,
)
from ..back.dominio.enums import (
    EstadoBoleto,
    EstadoCompra,
    EstadoPago,
    EstadoRifa,
    EstadoSorteo,
    MetodoPago,
    RolUsuario,
    TipoReporte,
)
from .base import RepositorioSQL, fecha, fecha_dt


class RepoUsuarios(RepositorioSQL[Usuario]):
    tabla = "usuarios"
    columnas = ("nombre", "correo", "telefono", "documento", "rol", "contrasena_hash", "activo")
    permitidos = frozenset({"id", *columnas})

    def _map(self, fila) -> Usuario:
        return Usuario(
            id=fila["id"],
            nombre=fila["nombre"],
            correo=fila["correo"],
            telefono=fila["telefono"] or "",
            documento=fila["documento"] or "",
            rol=RolUsuario(fila["rol"]),
            contrasena_hash=fila["contrasena_hash"] or "",
            activo=bool(fila["activo"]),
        )


class RepoRifas(RepositorioSQL[Rifa]):
    tabla = "rifas"
    columnas = (
        "titulo", "descripcion", "objetivo", "monto_recaudado", "fecha_inicio",
        "fecha_fin", "estado", "premio_nombre", "premio_usado",
    )
    permitidos = frozenset({"id", *columnas})

    def _map(self, fila) -> Rifa:
        return Rifa(
            id=fila["id"],
            titulo=fila["titulo"],
            descripcion=fila["descripcion"] or "",
            objetivo=fila["objetivo"],
            monto_recaudado=fila["monto_recaudado"],
            fecha_inicio=fecha(fila["fecha_inicio"]),
            fecha_fin=fecha(fila["fecha_fin"]),
            estado=EstadoRifa(fila["estado"]),
            premio_nombre=fila["premio_nombre"] or "",
            premio_usado=bool(fila["premio_usado"]),
        )


class RepoBoletos(RepositorioSQL[Boleto]):
    tabla = "boletos"
    columnas = (
        "numero", "precio", "rifa_id", "estado", "fecha_apartado",
        "comprador_id", "vendedor_id",
    )
    permitidos = frozenset({"id", *columnas})

    def _map(self, fila) -> Boleto:
        return Boleto(
            id=fila["id"],
            numero=fila["numero"],
            precio=fila["precio"],
            rifa_id=fila["rifa_id"],
            estado=EstadoBoleto(fila["estado"]),
            fecha_apartado=fecha_dt(fila["fecha_apartado"]),
            comprador_id=fila["comprador_id"],
            vendedor_id=fila["vendedor_id"],
        )


class RepoCompras(RepositorioSQL[Compra]):
    tabla = "compras"
    columnas = ("usuario_id", "metodo_pago", "estado", "fecha", "total_pagado")
    permitidos = frozenset({"id", *columnas})

    def __init__(self, db, repo_boletos: RepoBoletos) -> None:
        super().__init__(db)
        self.boletos = repo_boletos

    def guardar(self, compra: Compra) -> Compra:
        super().guardar(compra)
        for boleto in compra.boletos:
            if boleto.id:
                self.db.execute(
                    "INSERT OR IGNORE INTO compra_boletos(compra_id,boleto_id) VALUES(?,?)",
                    (compra.id, boleto.id),
                )
        return compra

    def eliminar(self, compra_id: int) -> None:
        self.db.execute("DELETE FROM compra_boletos WHERE compra_id=?", (compra_id,))
        super().eliminar(compra_id)

    def _map(self, fila) -> Compra:
        ids = [
            fila_boleto["boleto_id"]
            for fila_boleto in self.db.query(
                "SELECT boleto_id FROM compra_boletos WHERE compra_id=?", (fila["id"],)
            )
        ]
        boletos = [b for i in ids if (b := self.boletos.obtener(i)) is not None]
        return Compra(
            id=fila["id"],
            usuario_id=fila["usuario_id"],
            boletos=boletos,
            metodo_pago=MetodoPago(fila["metodo_pago"]),
            estado=EstadoCompra(fila["estado"]),
            fecha=fecha_dt(fila["fecha"]) or datetime.now(),
            total_pagado=fila["total_pagado"] or 0.0,
        )


class RepoPagos(RepositorioSQL[Pago]):
    tabla = "pagos"
    columnas = ("compra_id", "monto", "referencia", "estado", "fecha")
    permitidos = frozenset({"id", *columnas})

    def _map(self, fila) -> Pago:
        return Pago(
            id=fila["id"],
            compra_id=fila["compra_id"],
            monto=fila["monto"],
            referencia=fila["referencia"] or "",
            estado=EstadoPago(fila["estado"]),
            fecha=fecha_dt(fila["fecha"]) or datetime.now(),
        )


class RepoSorteos(RepositorioSQL[Sorteo]):
    tabla = "sorteos"
    columnas = ("rifa_id", "fecha_sorteo", "ganador_boleto_id", "estado", "semilla")
    permitidos = frozenset({"id", *columnas})

    def _map(self, fila) -> Sorteo:
        return Sorteo(
            id=fila["id"],
            rifa_id=fila["rifa_id"],
            fecha_sorteo=fecha_dt(fila["fecha_sorteo"]) or datetime.now(),
            ganador_boleto_id=fila["ganador_boleto_id"],
            estado=EstadoSorteo(fila["estado"]),
            semilla=fila["semilla"],
        )


class RepoMetas(RepositorioSQL[MetaRecaudacion]):
    tabla = "metas"
    columnas = ("rifa_id", "monto_meta", "monto_actual")
    permitidos = frozenset({"id", *columnas})

    def _map(self, fila) -> MetaRecaudacion:
        return MetaRecaudacion(
            id=fila["id"],
            rifa_id=fila["rifa_id"],
            monto_meta=fila["monto_meta"],
            monto_actual=fila["monto_actual"],
        )


class RepoReportes(RepositorioSQL[Reporte]):
    tabla = "reportes"
    columnas = ("rifa_id", "tipo", "fecha_generacion", "contenido")
    permitidos = frozenset({"id", *columnas})

    def _map(self, fila) -> Reporte:
        return Reporte(
            id=fila["id"],
            rifa_id=fila["rifa_id"],
            tipo=TipoReporte(fila["tipo"]),
            fecha_generacion=fecha_dt(fila["fecha_generacion"]) or datetime.now(),
            contenido=fila["contenido"] or "",
        )


class RepoComprobantes(RepositorioSQL[Comprobante]):
    tabla = "comprobantes"
    columnas = (
        "compra_id", "codigo_qr", "fecha_emision", "anulado", "numero", "total",
        "moneda", "rifa_titulo", "emitido_a", "metodo_pago", "boletos_json", "pago_id",
    )
    permitidos = frozenset({"id", *columnas})

    def _map(self, fila) -> Comprobante:
        claves = set(fila.keys())
        return Comprobante(
            id=fila["id"],
            compra_id=fila["compra_id"],
            codigo_qr=fila["codigo_qr"] or "",
            fecha_emision=fecha_dt(fila["fecha_emision"]) or datetime.now(),
            anulado=bool(fila["anulado"]),
            numero=(fila["numero"] or "") if "numero" in claves else "",
            total=(fila["total"] or 0.0) if "total" in claves else 0.0,
            moneda=(fila["moneda"] or "COP") if "moneda" in claves else "COP",
            rifa_titulo=(fila["rifa_titulo"] or "") if "rifa_titulo" in claves else "",
            emitido_a=(fila["emitido_a"] or "") if "emitido_a" in claves else "",
            metodo_pago=(fila["metodo_pago"] or "") if "metodo_pago" in claves else "",
            boletos_json=(fila["boletos_json"] or "") if "boletos_json" in claves else "",
            pago_id=fila["pago_id"] if "pago_id" in claves else None,
        )
