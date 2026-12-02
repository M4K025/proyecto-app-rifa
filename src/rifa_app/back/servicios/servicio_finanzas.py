"""Servicio Finanzas: administración real de ingresos de dinero.

Lee los pagos persistidos (no inventa datos), reconcilia recaudación, desglosa
por método, y exporta CSV. `monto_recaudado` de la rifa es la fuente de verdad
para lo recaudado; los pagos son la pista de auditoría.
"""

from __future__ import annotations

import csv
import io

from ..dominio import EstadoCompra, EstadoPago
from ...util import a_decimal, formato_cop


class ServicioFinanzas:
    def __init__(self, repo_pagos, repo_compras, repo_rifas, repo_boletos, repo_comprobantes):
        self.pagos = repo_pagos
        self.compras = repo_compras
        self.rifas = repo_rifas
        self.boletos = repo_boletos
        self.comprobantes = repo_comprobantes

    # ----------------------------------------------------------- interno
    def _rifa_de_compra(self, compra_id: int) -> int | None:
        compra = self.compras.obtener(compra_id)
        if compra is None:
            return None
        for boleto in compra.boletos:
            return boleto.rifa_id
        return None

    def listar_pagos(self, rifa_id: int | None = None, estado: EstadoPago | None = None) -> list[dict]:
        """Todos los pagos con contexto (compra, usuario, rifa, método)."""
        filas: list[dict] = []
        for pago in self.pagos.listar():
            compra = self.compras.obtener(pago.compra_id)
            rid = self._rifa_de_compra(pago.compra_id)
            if rifa_id is not None and rid != rifa_id:
                continue
            if estado is not None and pago.estado is not estado:
                continue
            filas.append(
                {
                    "pago_id": pago.id,
                    "compra_id": pago.compra_id,
                    "rifa_id": rid,
                    "usuario_id": compra.usuario_id if compra else None,
                    "metodo_pago": compra.metodo_pago.value if compra else None,
                    "monto": float(a_decimal(pago.monto)),
                    "referencia": pago.referencia,
                    "estado": pago.estado.value,
                    "fecha": pago.fecha.isoformat(),
                    "compra_estado": compra.estado.value if compra else None,
                }
            )
        filas.sort(key=lambda f: f["pago_id"])
        return filas

    # ------------------------------------------------------------ público
    def ingresos_por_metodo(self, rifa_id: int | None = None) -> dict[str, float]:
        """Suma aprobada por método de pago."""
        desglose: dict[str, object] = {}
        for fila in self.listar_pagos(rifa_id, EstadoPago.APROBADO):
            clave = fila["metodo_pago"] or "OTRO"
            desglose[clave] = a_decimal(desglose.get(clave, 0)) + a_decimal(fila["monto"])
        return {k: float(v) for k, v in desglose.items()}

    def resumen(self, rifa_id: int | None = None) -> dict[str, object]:
        rifa = self.rifas.obtener(rifa_id) if rifa_id else None
        aprobados = self.listar_pagos(rifa_id, EstadoPago.APROBADO)
        pendientes = self.listar_pagos(rifa_id, EstadoPago.PENDIENTE)
        rechazados = self.listar_pagos(rifa_id, EstadoPago.RECHAZADO)
        ingresado_bruto = sum(a_decimal(f["monto"]) for f in aprobados)
        reembolsado = sum(
            a_decimal(f["monto"]) for f in rechazados if f["compra_estado"] == EstadoCompra.ANULADA.value
        )
        recaudado = a_decimal(rifa.monto_recaudado) if rifa else ingresado_bruto - reembolsado
        objetivo = a_decimal(rifa.objetivo) if rifa else a_decimal(0)
        comprobantes = self.comprobantes.listar()
        if rifa_id is not None:
            ids_compra = {f["compra_id"] for f in aprobados + pendientes + rechazados}
            comprobantes = [c for c in comprobantes if c.compra_id in ids_compra]
        vendidos = len([b for b in self.boletos.listar()
                        if (rifa_id is None or b.rifa_id == rifa_id) and b.estado.value == "VENDIDO"])
        return {
            "rifa_id": rifa_id,
            "moneda": "COP",
            "recaudado": float(recaudado),
            "recaudado_formateado": formato_cop(recaudado),
            "objetivo": float(objetivo),
            "porcentaje": float(round(recaudado / objetivo * 100, 2)) if objetivo else 0.0,
            "ingresado_bruto": float(ingresado_bruto),
            "reembolsado": float(reembolsado),
            "pendiente_por_cobrar": float(sum(a_decimal(f["monto"]) for f in pendientes)),
            "pagos_aprobados": len(aprobados),
            "pagos_pendientes": len(pendientes),
            "pagos_rechazados": len(rechazados),
            "boletos_vendidos": vendidos,
            "ingresos_por_metodo": self.ingresos_por_metodo(rifa_id),
            "recibos_emitidos": len(comprobantes),
            "recibos_anulados": len([c for c in comprobantes if c.anulado]),
        }

    def exportar_csv(self, rifa_id: int | None = None) -> str:
        """CSV de pagos (ingresos reales) para contabilidad."""
        salida = io.StringIO()
        campos = ["pago_id", "compra_id", "rifa_id", "usuario_id", "metodo_pago",
                  "monto", "referencia", "estado", "fecha", "compra_estado"]
        escritor = csv.DictWriter(salida, fieldnames=campos)
        escritor.writeheader()
        for fila in self.listar_pagos(rifa_id):
            escritor.writerow({k: fila.get(k) for k in campos})
        return salida.getvalue()
