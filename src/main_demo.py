"""Demo rápida en memoria: misma Api, sin archivos ni servidor."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rifa_app.api.contratos import ComprarRequest, CrearRifaRequest  # noqa: E402
from rifa_app.configuracion import CANTIDAD_BOLETOS, META_POR_DEFECTO, PRECIO_BOLETO  # noqa: E402
from rifa_app.fabrica import crear_api_memoria  # noqa: E402


def main() -> None:
    api, _ = crear_api_memoria()
    rifa, meta = api.post_rifas(
        CrearRifaRequest("Rifa $2.000.000 en efectivo", PRECIO_BOLETO, CANTIDAD_BOLETOS, META_POR_DEFECTO)
    )
    tablero = api.get_tablero(rifa.id)
    print(f"Rifa #{rifa.id}: {len(tablero)} boletos de ${PRECIO_BOLETO:,.0f}")

    comprador = api.get_usuario_por_correo("cliente@rifa.test")
    boleto = next(b for b in tablero if b.numero == 5)
    compra, pago, comprobante = api.post_compras(
        ComprarRequest(comprador.id, [boleto.id])
    )
    print(f"Compra #{compra.id} total=${compra.total:,.0f} {compra.estado.value} pago={pago.estado.value}")
    print(comprobante.enviar_por_correo(comprador.correo) if comprobante else "sin comprobante")

    reporte = api.get_reporte(rifa.id)
    print(reporte.exportar())
    print(f"Meta: {meta.monto_actual:,.0f}/{meta.monto_meta:,.0f} ({meta.porcentaje()}%)")


if __name__ == "__main__":
    main()
