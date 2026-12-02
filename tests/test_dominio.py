"""Pruebas unitarias del dominio (reglas puras, sin BD)."""

from __future__ import annotations

import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rifa_app.back.dominio import (  # noqa: E402
    Boleto,
    Compra,
    Comprobante,
    EstadoBoleto,
    EstadoCompra,
    EstadoPago,
    EstadoSorteo,
    MetaRecaudacion,
    Pago,
    Reporte,
    Rifa,
    Sorteo,
    TipoReporte,
    Usuario,
)
from rifa_app.errores import Conflicto, ErrorValidacion  # noqa: E402


class TestUsuario(unittest.TestCase):
    def test_registro_valida_correo_y_almacena_hash(self):
        usuario = Usuario(0, "Ana", "ana@mail.com")
        usuario.registrar("secreto123")
        self.assertNotEqual(usuario.contrasena_hash, "secreto123")
        self.assertTrue(usuario.verificar_contrasena("secreto123"))
        self.assertFalse(usuario.verificar_contrasena("otra"))

    def test_correo_invalido_y_clave_corta(self):
        with self.assertRaises(ErrorValidacion):
            Usuario(0, "Ana", "sin-arroba").registrar("abc")
        with self.assertRaises(ErrorValidacion):
            Usuario(0, "Ana", "ana@mail.com").registrar("corta")

    def test_actualizar_rechaza_campos_desconocidos(self):
        usuario = Usuario(0, "Ana", "ana@mail.com")
        with self.assertRaises(ErrorValidacion):
            usuario.actualizar(rol="ADMIN", sql="DROP TABLE")


class TestBoleto(unittest.TestCase):
    def setUp(self):
        self.boleto = Boleto(1, 5, 50_000, rifa_id=1)

    def test_ciclo_de_estados(self):
        self.boleto.reservar(7)
        self.assertIs(self.boleto.estado, EstadoBoleto.APARTADO)
        self.assertEqual(self.boleto.comprador_id, 7)
        self.boleto.marcar_vendido()
        self.assertIs(self.boleto.estado, EstadoBoleto.VENDIDO)
        with self.assertRaises(Conflicto):
            self.boleto.reservar(8)

    def test_liberar_permite_reventa(self):
        self.boleto.reservar(7)
        self.boleto.liberar()
        self.assertIs(self.boleto.estado, EstadoBoleto.DISPONIBLE)
        self.assertIsNone(self.boleto.fecha_apartado)

    def test_precio_invalido(self):
        with self.assertRaises(ErrorValidacion):
            Boleto(1, 0, 0, 1)


class TestCompraYPago(unittest.TestCase):
    def setUp(self):
        self.boletos = [Boleto(1, 1, 50_000, 1), Boleto(2, 2, 50_000, 1)]
        for boleto in self.boletos:
            boleto.reservar(3)

    def test_total_y_confirmacion(self):
        compra = Compra(0, 3, self.boletos)
        self.assertEqual(compra.total, 100_000)
        compra.confirmar()
        self.assertIs(compra.estado, EstadoCompra.CONFIRMADA)
        self.assertTrue(all(b.esta_vendido for b in self.boletos))

    def test_anular_libera_todos_los_boletos(self):
        compra = Compra(0, 3, self.boletos)
        compra.confirmar()
        compra.anular()
        self.assertIs(compra.estado, EstadoCompra.ANULADA)
        self.assertTrue(all(b.estado is EstadoBoleto.DISPONIBLE for b in self.boletos))

    def test_pago_no_se_puede_aprobar_dos_veces(self):
        pago = Pago(1, 1, 50_000)
        pago.aprobar()
        self.assertIs(pago.estado, EstadoPago.APROBADO)
        with self.assertRaises(Conflicto):
            pago.aprobar()


class TestRifaMetaSorteoReporte(unittest.TestCase):
    def test_rifa_abonar_y_reembolsar(self):
        rifa = Rifa(1, "Rifa", objetivo=100_000)
        rifa.crear()
        rifa.abonar(40_000)
        rifa.reembolsar(10_000)
        self.assertEqual(rifa.monto_recaudado, 30_000)
        with self.assertRaises(ErrorValidacion):
            rifa.abonar(-5)

    def test_meta_porcentaje(self):
        meta = MetaRecaudacion(1, 1, monto_meta=200, monto_actual=50)
        self.assertEqual(meta.porcentaje(), 25.0)
        meta.actualizar_monto(-50)
        self.assertEqual(meta.monto_actual, 0)

    def test_sorteo_con_semilla_es_reproducible(self):
        first = Sorteo(1, 1, datetime.now())
        ganador = first.realizar_sorteo([1, 2, 3], seed=42)
        self.assertIn(ganador, [1, 2, 3])
        second = Sorteo(2, 1, datetime.now())
        self.assertEqual(second.realizar_sorteo([1, 2, 3], seed=42), ganador)
        self.assertIs(first.estado, EstadoSorteo.REALIZADO)
        with self.assertRaises(ErrorValidacion):
            Sorteo(3, 1).realizar_sorteo([], seed=1)

    def test_reporte_json(self):
        reporte = Reporte(1, 1, TipoReporte.RECAUDACION)
        reporte.generar({"recaudado": 50_000, "vendidos": 1})
        self.assertEqual(reporte.resumen()["vendidos"], 1)
        self.assertIn("recaudado: 50000", reporte.exportar())
        self.assertIn("Comprobante", Comprobante(1, 1, "QR-1").enviar_por_correo("a@b.com"))


if __name__ == "__main__":
    unittest.main()
