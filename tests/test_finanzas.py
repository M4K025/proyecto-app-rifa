"""Pruebas de ingresos reales y recibo autogenerado."""

from __future__ import annotations

import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app import crear_api  # noqa: E402
from rifa_app.api.contratos import CrearRifaRequest  # noqa: E402
from rifa_app.back.dominio import EstadoPago  # noqa: E402
from rifa_app.util.dinero import a_decimal, formato_cop, redondear_dinero, total  # noqa: E402
from rifa_app.util.recibo import render_html, render_txt  # noqa: E402


class TestDinero(unittest.TestCase):
    def test_decimal_exacto_y_formato(self):
        self.assertEqual(redondear_dinero(2.5, 1) + redondear_dinero(2.5, 1), 5)
        self.assertEqual(total([0.1, 0.2, 50_000.0], 1), Decimal("50000.3"))
        self.assertEqual(total([0.1, 0.2, 50_000.0]), 50_000)
        self.assertEqual(formato_cop(2_000_000), "$2.000.000")
        self.assertEqual(formato_cop(50_000), "$50.000")
        self.assertEqual(str(a_decimal("50000.0")), "50000.0")


class TestReciboEIngresos(unittest.TestCase):
    def setUp(self):
        self.api, self.db = crear_api(":memory:")
        self.addCleanup(self.db.close)
        self.rifa, _ = self.api.post_rifas(CrearRifaRequest("Rifa ingresos", 50_000, 10))
        self.usuario = self.api.get_usuario_por_correo("cliente@rifa.test")
        self.organizador = self.api.get_usuario_por_correo("organizador@rifa.test")

    def _comprar(self, numero_boleto: int = 0):
        boleto = [b for b in self.api.get_tablero(self.rifa.id) if b.numero == numero_boleto][0]
        return self.api.comprar_un_boleto(self.usuario.id, boleto.id)

    def test_comprar_un_boleto_genera_recibo_automatico(self):
        compra, pago, comprobante = self._comprar()
        self.assertIs(pago.estado, EstadoPago.APROBADO)
        self.assertIsNotNone(comprobante)
        self.assertEqual(comprobante.numero, "R-000001")
        self.assertEqual(comprobante.total, 50_000)
        self.assertEqual(comprobante.moneda, "COP")
        self.assertEqual(comprobante.emitido_a, "Cliente demo")
        self.assertEqual(comprobante.metodo_pago, "EFECTIVO")
        self.assertEqual(comprobante.rifa_titulo, "Rifa ingresos")
        self.assertEqual(comprobante.pago_id, pago.id)
        self.assertEqual(len(comprobante.boletos()), 1)
        # persistido
        self.assertEqual(self.api.get_comprobante(comprobante.id).numero, "R-000001")
        self.assertEqual(len(self.api.get_comprobantes()), 1)

    def test_render_recibo_html_y_txt(self):
        _, _, comprobante = self._comprar()
        html = render_html(comprobante)
        txt = render_txt(comprobante)
        self.assertIn("R-000001", html)
        self.assertIn("$50.000", html)
        self.assertIn(comprobante.codigo_qr, html)
        self.assertIn("window.print", html)
        self.assertIn("TOTAL PAGADO", txt)
        self.assertIn("$50.000 COP", txt)

    def test_administracion_de_ingresos_reales(self):
        self._comprar(0)
        self._comprar(1)
        resumen = self.api.get_ingresos(self.rifa.id)
        self.assertEqual(resumen["recaudado"], 100_000)
        self.assertEqual(resumen["objetivo"], 2_000_000)
        self.assertEqual(resumen["pagos_aprobados"], 2)
        self.assertEqual(resumen["boletos_vendidos"], 2)
        self.assertEqual(resumen["ingresos_por_metodo"]["EFECTIVO"], 100_000)
        self.assertEqual(resumen["recibos_emitidos"], 2)

        pagos = self.api.get_movimientos_pago(self.rifa.id, "APROBADO")
        self.assertEqual(len(pagos), 2)

        csv = self.api.get_ingresos_csv(self.rifa.id)
        self.assertIn("pago_id", csv)
        self.assertIn("EFECTIVO", csv)
        self.assertEqual(len(csv.strip().splitlines()), 3)  # encabezado + 2

    def test_cancelar_anula_recibo_y_revierte_ingresos(self):
        compra, _, comprobante = self._comprar()
        self.api.post_compras_cancelar(compra.id)
        resumen = self.api.get_ingresos(self.rifa.id)
        self.assertEqual(resumen["recaudado"], 0)
        self.assertEqual(resumen["recibos_anulados"], 1)
        self.assertTrue(self.api.get_comprobante(comprobante.id).anulado)


if __name__ == "__main__":
    unittest.main()
