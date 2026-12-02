"""Prueba de humo final (sin dependencias, SQLite en memoria)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rifa_app.api.contratos import ComprarRequest, CrearRifaRequest  # noqa: E402
from rifa_app.back.dominio import EstadoBoleto, EstadoPago  # noqa: E402
from rifa_app.fabrica import crear_api  # noqa: E402


def test_producto_final() -> None:
    api, db = crear_api(":memory:")
    try:
        rifa, _ = api.post_rifas(CrearRifaRequest("Rifa final", 50_000, 10))
        assert len(api.get_tablero(rifa.id)) == 10

        usuario = api.get_usuario_por_correo("cliente@rifa.test")
        boleto = api.get_tablero(rifa.id)[0]
        compra, pago, comprobante = api.post_compras(
            ComprarRequest(usuario.id, [boleto.id])
        )
        assert compra.total == 50_000
        assert pago.estado is EstadoPago.APROBADO
        assert comprobante is not None

        reporte = api.get_reporte(rifa.id).resumen()
        assert reporte["vendidos"] == 1
        assert reporte["disponibles"] == 9

        sorteo = api.post_sorteo(rifa.id, seed=7)
        assert sorteo.ganador_boleto_id == boleto.id
        assert api.get_tablero(rifa.id)[0].estado is EstadoBoleto.VENDIDO
    finally:
        db.close()


if __name__ == "__main__":
    test_producto_final()
    print("OK producto final: rifa+compra+pago+reporte+sorteo con ORM SQLite")
