"""Pruebas de servicios y ORM (memoria y SQLite)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app import crear_api, crear_api_memoria  # noqa: E402
from rifa_app.api.contratos import ApartarRequest, ComprarRequest, CrearRifaRequest  # noqa: E402
from rifa_app.back.dominio import EstadoBoleto, EstadoCompra, EstadoPago  # noqa: E402
from rifa_app.errores import Conflicto, ErrorValidacion, NoEncontrado  # noqa: E402
from rifa_app.orm import Database, RepoBoletos  # noqa: E402


class BaseApiTest(unittest.TestCase):
    def crear(self, sqlite: bool = False):
        if sqlite:
            api, db = crear_api(":memory:")
            self.addCleanup(db.close)
        else:
            api, _ = crear_api_memoria()
        rifa, meta = api.post_rifas(CrearRifaRequest("Rifa test", 50_000, 10))
        return api, rifa, meta

    def comprador(self, api):
        return api.get_usuario_por_correo("cliente@rifa.test")


class TestServicios(BaseApiTest):
    def test_crear_rifa_genera_boletos_y_meta(self):
        api, rifa, meta = self.crear()
        self.assertEqual(len(api.get_tablero(rifa.id)), 10)
        self.assertEqual(meta.monto_meta, 2_000_000)

    def test_compra_aprobar_incrementa_recaudado_y_emite_comprobante(self):
        api, rifa, meta = self.crear()
        usuario = self.comprador(api)
        boleto = api.get_tablero(rifa.id)[0]
        compra, pago, comprobante = api.post_compras(
            ComprarRequest(usuario.id, [boleto.id])
        )
        self.assertIs(pago.estado, EstadoPago.APROBADO)
        self.assertIs(compra.estado, EstadoCompra.CONFIRMADA)
        self.assertIsNotNone(comprobante)
        self.assertEqual(api.get_rifa(rifa.id).monto_recaudado, 50_000)
        self.assertIs(api.get_tablero(rifa.id)[0].estado, EstadoBoleto.VENDIDO)

    def test_pago_pendiente_y_rechazo_libera_boleto(self):
        api, rifa, _ = self.crear()
        usuario = self.comprador(api)
        boleto = api.get_tablero(rifa.id)[0]
        compra, pago, comprobante = api.post_compras(
            ComprarRequest(usuario.id, [boleto.id], auto_aprobar=False)
        )
        self.assertIs(pago.estado, EstadoPago.PENDIENTE)
        self.assertIsNone(comprobante)
        self.assertEqual(len(api.get_pagos_pendientes()), 1)
        api.post_pago_rechazar(pago.id)
        self.assertEqual(api.get_rifa(rifa.id).monto_recaudado, 0)
        self.assertIs(api.get_tablero(rifa.id)[0].estado, EstadoBoleto.DISPONIBLE)

    def test_aprobacion_manual_de_pago(self):
        api, rifa, _ = self.crear()
        usuario = self.comprador(api)
        boleto = api.get_tablero(rifa.id)[0]
        _, pago, _ = api.post_compras(ComprarRequest(usuario.id, [boleto.id], auto_aprobar=False))
        compra, pago, comprobante = api.post_pago_aprobar(pago.id)
        self.assertIs(compra.estado, EstadoCompra.CONFIRMADA)
        self.assertIsNotNone(comprobante)
        self.assertEqual(api.get_rifa(rifa.id).monto_recaudado, 50_000)

    def test_cancelar_revierte_monto_y_libera_boletos(self):
        api, rifa, _ = self.crear()
        usuario = self.comprador(api)
        boleto = api.get_tablero(rifa.id)[0]
        compra, _, comprobante = api.post_compras(ComprarRequest(usuario.id, [boleto.id]))
        api.post_compras_cancelar(compra.id)
        self.assertEqual(api.get_rifa(rifa.id).monto_recaudado, 0)
        self.assertIs(api.get_tablero(rifa.id)[0].estado, EstadoBoleto.DISPONIBLE)
        self.assertIs(api.get_compras()[0].estado, EstadoCompra.ANULADA)
        self.assertTrue(api.servicios["compras"].comprobantes.obtener(comprobante.id).anulado)

    def test_no_se_puede_comprar_dos_veces_el_mismo_boleto(self):
        api, rifa, _ = self.crear()
        usuario = self.comprador(api)
        boleto = api.get_tablero(rifa.id)[0]
        with self.assertRaises(ErrorValidacion):
            api.post_compras(ComprarRequest(usuario.id, [boleto.id, boleto.id]))

    def test_no_se_puede_comprar_boleto_de_otra_rifa(self):
        api, rifa, _ = self.crear()
        otra, _ = api.post_rifas(CrearRifaRequest("Otra", 50_000, 5))
        usuario = self.comprador(api)
        ids = [api.get_tablero(rifa.id)[0].id, api.get_tablero(otra.id)[0].id]
        with self.assertRaises(ErrorValidacion):
            api.post_compras(ComprarRequest(usuario.id, ids))

    def test_no_se_puede_comprar_boleto_apartado_por_otro(self):
        api, rifa, _ = self.crear()
        usuario = self.comprador(api)
        organizador = api.get_usuario_por_correo("organizador@rifa.test")
        boleto = api.get_tablero(rifa.id)[0]
        api.post_apartar(ApartarRequest(boleto.id, organizador.id))
        with self.assertRaises(Conflicto):
            api.post_compras(ComprarRequest(usuario.id, [boleto.id]))

    def test_sorteo_unico_y_reporte(self):
        api, rifa, _ = self.crear()
        usuario = self.comprador(api)
        boleto = api.get_tablero(rifa.id)[0]
        api.post_compras(ComprarRequest(usuario.id, [boleto.id]))
        sorteo = api.post_sorteo(rifa.id, seed=1)
        self.assertEqual(sorteo.ganador_boleto_id, boleto.id)
        with self.assertRaises(ValueError):
            api.post_sorteo(rifa.id, seed=1)
        resumen = api.get_reporte(rifa.id).resumen()
        self.assertEqual(resumen["vendidos"], 1)
        self.assertEqual(resumen["recaudado"], 50_000)


class TestSQLite(BaseApiTest):
    def test_sqlite_funciona_igual_que_memoria(self):
        api, rifa, _ = self.crear(sqlite=True)
        self.assertEqual(len(api.get_tablero(rifa.id)), 10)
        usuario = self.comprador(api)
        compra, pago, comprobante = api.post_compras(
            ComprarRequest(usuario.id, [api.get_tablero(rifa.id)[1].id])
        )
        self.assertIs(pago.estado, EstadoPago.APROBADO)
        self.assertIsNotNone(comprobante)
        self.assertEqual(api.get_reporte(rifa.id).resumen()["vendidos"], 1)

    def test_filtros_sql_multiples_y_whitelist(self):
        db = Database(":memory:")
        self.addCleanup(db.close)
        repo = RepoBoletos(db)
        self.assertEqual(repo.buscar_por(rifa_id=1, estado="DISPONIBLE"), [])
        with self.assertRaises(ValueError):
            repo.buscar_por(**{"rifa_id OR 1=1": 1})

    def test_restriccion_unica_de_numero_por_rifa(self):
        from rifa_app.back.dominio import Boleto, Rifa
        from rifa_app.orm import RepoRifas

        db = Database(":memory:")
        self.addCleanup(db.close)
        rifa = RepoRifas(db).guardar(Rifa(0, "Rifa", objetivo=100_000))
        repo = RepoBoletos(db)
        repo.guardar(Boleto(0, 1, 50_000, rifa.id))
        with self.assertRaises(Exception):
            repo.guardar(Boleto(0, 1, 50_000, rifa.id))

    def test_usuario_inexistente_no_puede_comprar(self):
        api, rifa, _ = self.crear(sqlite=True)
        with self.assertRaises(NoEncontrado):
            api.post_compras(ComprarRequest(999_999, [api.get_tablero(rifa.id)[0].id]))


if __name__ == "__main__":
    unittest.main()
