"""Pruebas de integración del servidor HTTP real (stdlib)."""

from __future__ import annotations

import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app import crear_api  # noqa: E402
from rifa_app.api.servidor import crear_servidor  # noqa: E402
from rifa_app.configuracion import RUTA_WEB  # noqa: E402


def llamar(base: str, ruta: str, metodo: str = "GET", cuerpo=None, token: str | None = None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    cabeceras = {"Content-Type": "application/json"}
    if token:
        cabeceras["Authorization"] = "Bearer " + token
    peticion = urllib.request.Request(base + ruta, data=datos, headers=cabeceras, method=metodo)
    try:
        with urllib.request.urlopen(peticion, timeout=5) as respuesta:
            return respuesta.status, json.loads(respuesta.read() or b"null"), dict(respuesta.headers)
    except urllib.error.HTTPError as error:
        cuerpo = error.read()
        error.close()
        return error.code, json.loads(cuerpo or b"null"), dict(error.headers)


class TestServidorHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        api, cls.db = crear_api(":memory:")
        cls.servidor = crear_servidor(api, "127.0.0.1", 0)
        cls.base = cls.servidor.direccion
        cls.hilo = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.hilo.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()
        cls.db.close()

    def test_salud_y_frontend(self):
        codigo, datos, _ = llamar(self.base, "/api/salud")
        self.assertEqual(codigo, 200)
        self.assertEqual(datos["estado"], "ok")
        with urllib.request.urlopen(self.base + "/", timeout=5) as respuesta:
            html = respuesta.read().decode()
        self.assertIn("Rifa App", html)
        self.assertIn("Tablero de números", html)
        self.assertTrue((RUTA_WEB / "app.js").is_file())

    def test_autenticacion_y_roles(self):
        codigo, _, _ = llamar(
            self.base, "/api/rifas", "POST", {"titulo": "Sin login", "precio_boleto": 1, "cantidad_boletos": 1}
        )
        self.assertEqual(codigo, 401)
        codigo, datos, _ = llamar(
            self.base, "/api/auth/login", "POST",
            {"correo": "organizador@rifa.test", "contrasena": "rifa2026"},
        )
        self.assertEqual(codigo, 200)
        self.token = datos["token"]
        self.assertTrue(self.token)
        codigo, datos, _ = llamar(self.base, "/api/auth/me", token=self.token)
        self.assertEqual(datos["rol"], "ORGANIZADOR")

        codigo, _, _ = llamar(
            self.base, "/api/auth/login", "POST",
            {"correo": "organizador@rifa.test", "contrasena": "mala"},
        )
        self.assertEqual(codigo, 401)

    def test_flujo_completo_por_http(self):
        _, datos, _ = llamar(
            self.base, "/api/auth/login", "POST",
            {"correo": "organizador@rifa.test", "contrasena": "rifa2026"},
        )
        token = datos["token"]
        codigo, datos, cabeceras = llamar(
            self.base, "/api/rifas", "POST",
            {
                "titulo": "Rifa HTTP", "precio_boleto": 50_000, "cantidad_boletos": 12,
                "objetivo": 600_000,
            },
            token,
        )
        self.assertEqual(codigo, 201)
        rifa_id = datos["rifa"]["id"]
        self.assertEqual(cabeceras.get("Access-Control-Allow-Origin"), "*")

        codigo, boletos, _ = llamar(self.base, f"/api/rifas/{rifa_id}/boletos")
        self.assertEqual(len(boletos), 12)

        codigo, datos, _ = llamar(
            self.base, "/api/compras", "POST",
            {"usuario_id": 2, "boleto_ids": [boletos[0]["id"]], "auto_aprobar": False},
        )
        self.assertEqual(codigo, 201)
        self.assertEqual(datos["pago"]["estado"], "PENDIENTE")
        pago_id = datos["pago"]["id"]

        codigo, pendientes, _ = llamar(self.base, "/api/pagos/pendientes", token=token)
        self.assertEqual(codigo, 200)
        self.assertTrue(any(p["id"] == pago_id for p in pendientes))

        codigo, datos, _ = llamar(self.base, f"/api/pagos/{pago_id}/aprobar", "POST", token=token)
        self.assertEqual(codigo, 200)
        self.assertEqual(datos["pago"]["estado"], "APROBADO")

        codigo, datos, _ = llamar(self.base, f"/api/reportes?rifa={rifa_id}", token=token)
        self.assertEqual(codigo, 200)
        self.assertEqual(datos["resumen"]["recaudado"], 50_000)

        codigo, datos, _ = llamar(self.base, "/api/sorteos", "POST", {"rifa_id": rifa_id, "seed": 3}, token)
        self.assertEqual(codigo, 201)
        self.assertIsNotNone(datos["ganador_boleto_id"])

    def test_errores_http(self):
        codigo, datos, _ = llamar(self.base, "/api/rifas/9999/boletos")
        self.assertEqual(codigo, 200)  # tablero vacío: la rifa no existe devuelve []
        codigo, datos, _ = llamar(self.base, "/api/reportes?rifa=9999", token=self._token())
        self.assertEqual(codigo, 404)
        codigo, datos, _ = llamar(self.base, "/api/ruta-inexistente")
        self.assertEqual(codigo, 404)
        codigo, datos, _ = llamar(
            self.base, "/api/compras", "POST", {"usuario_id": 2, "boleto_ids": []}
        )
        self.assertEqual(codigo, 400)

    def test_comprar_un_boleto_y_recibo_autogenerado(self):
        _, datos, _ = llamar(
            self.base, "/api/auth/login", "POST",
            {"correo": "organizador@rifa.test", "contrasena": "rifa2026"},
        )
        token = datos["token"]
        codigo, datos, _ = llamar(
            self.base, "/api/rifas", "POST",
            {"titulo": "Rifa recibo", "precio_boleto": 50_000, "cantidad_boletos": 5},
            token,
        )
        self.assertEqual(codigo, 201)
        rifa_id = datos["rifa"]["id"]
        _, boletos, _ = llamar(self.base, f"/api/rifas/{rifa_id}/boletos")

        codigo, datos, _ = llamar(
            self.base, f"/api/boletos/{boletos[0]['id']}/comprar", "POST", {"usuario_id": 2}
        )
        self.assertEqual(codigo, 201)
        self.assertIsNotNone(datos["comprobante"])
        comp_id = datos["comprobante"]["id"]
        self.assertTrue(datos["comprobante"]["numero"].startswith("R-"))

        # recibo autogenerado recuperable en JSON, HTML imprimible y texto
        with urllib.request.urlopen(self.base + f"/api/comprobantes/{comp_id}", timeout=5) as r:
            recibo = json.loads(r.read())
            self.assertEqual(recibo["total"], 50_000)
        with urllib.request.urlopen(self.base + f"/api/comprobantes/{comp_id}/recibo.html", timeout=5) as r:
            html = r.read().decode()
            self.assertIn("Recibo de compra", html)
            self.assertIn("window.print", html)
        with urllib.request.urlopen(self.base + f"/api/comprobantes/{comp_id}/recibo.txt", timeout=5) as r:
            self.assertIn("TOTAL PAGADO", r.read().decode())

        # administración de ingresos (organizador)
        codigo, datos, _ = llamar(self.base, f"/api/ingresos?rifa={rifa_id}", token=token)
        self.assertEqual(codigo, 200)
        self.assertEqual(datos["resumen"]["recaudado"], 50_000)
        self.assertEqual(datos["resumen"]["ingresos_por_metodo"]["EFECTIVO"], 50_000)
        self.assertEqual(len(datos["pagos"]), 1)
        codigo, _, _ = llamar(self.base, f"/api/ingresos?rifa={rifa_id}")  # sin token
        self.assertEqual(codigo, 401)
        with urllib.request.urlopen(
            urllib.request.Request(
                self.base + f"/api/ingresos.csv?rifa={rifa_id}",
                headers={"Authorization": "Bearer " + token},
            ), timeout=5,
        ) as r:
            cuerpo = r.read().decode()
            self.assertIn("text/csv", r.headers.get("Content-Type", ""))
            self.assertIn("pago_id", cuerpo)

    def _token(self) -> str:
        _, datos, _ = llamar(
            self.base, "/api/auth/login", "POST",
            {"correo": "organizador@rifa.test", "contrasena": "rifa2026"},
        )
        return datos["token"]


if __name__ == "__main__":
    unittest.main()
