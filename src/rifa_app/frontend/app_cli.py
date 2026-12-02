"""Frontend CLI: consume exclusivamente la fachada Api.

No importa dominio, servicios ni ORM. Toda la interacción pasa por métodos
públicos de Api, igual que el frontend web.
"""

from __future__ import annotations

from ..api.contratos import ApartarRequest, ComprarRequest, CrearRifaRequest
from ..configuracion import CANTIDAD_BOLETOS, META_POR_DEFECTO, PRECIO_BOLETO
from ..errores import ErrorRifa


def _input(mensaje: str, predeterminado: str = "") -> str:
    valor = input(f"{mensaje} [{predeterminado}]: ").strip()
    return valor or predeterminado


def main(api) -> None:
    print("== RIFA APP — FRONTEND -> API -> BACK -> ORM ==")
    print("Escriba 0 para salir. Para la interfaz web: python rifa.py --servir")
    while True:
        print(
            "\n1.Crear rifa  2.Ver rifas  3.Tablero  4.Registrarse  5.Apartar"
            "\n6.Comprar     7.Sorteo     8.Reporte  9.Pagos pendientes  10.Cancelar  0.Salir"
        )
        try:
            opcion = _input("Opción", "0")
        except (EOFError, KeyboardInterrupt):
            print("\nHasta luego")
            break
        try:
            if opcion == "1":
                titulo = _input("Título", f"Rifa ${META_POR_DEFECTO:,.0f}")
                precio = float(_input("Precio boleto", str(int(PRECIO_BOLETO))))
                cantidad = int(_input("Cantidad", str(CANTIDAD_BOLETOS)))
                rifa, meta = api.post_rifas(
                    CrearRifaRequest(titulo, precio, cantidad, objetivo=META_POR_DEFECTO)
                )
                print(f"Rifa #{rifa.id}: {cantidad} boletos de ${precio:,.0f}. Meta ${meta.monto_meta:,.0f}")
            elif opcion == "2":
                rifas = api.get_rifas()
                if not rifas:
                    print("No hay rifas activas.")
                for rifa in rifas:
                    porcentaje = rifa.monto_recaudado / rifa.objetivo * 100
                    print(
                        f"#{rifa.id} {rifa.titulo}: ${rifa.monto_recaudado:,.0f}/"
                        f"${rifa.objetivo:,.0f} ({porcentaje:.1f}%) {rifa.estado.value}"
                    )
            elif opcion == "3":
                rifa_id = int(_input("Rifa id", "1"))
                for boleto in api.get_tablero(rifa_id):
                    print(f"  #{boleto.numero:02d} id={boleto.id} ${boleto.precio:,.0f} {boleto.estado.value}")
            elif opcion == "4":
                nombre = _input("Nombre", "Ana")
                correo = _input("Correo", "ana@mail.com")
                contrasena = _input("Contraseña (>=6)", "ana12345")
                usuario = api.post_usuarios(nombre, correo, contrasena)
                print(f"Usuario #{usuario.id}: {usuario.nombre} ({usuario.rol.value})")
            elif opcion == "5":
                boleto_id = int(_input("Boleto id", "1"))
                comprador_id = int(_input("Usuario id", "1"))
                boleto = api.post_apartar(ApartarRequest(boleto_id, comprador_id))
                print(f"Apartado #{boleto.numero:02d} -> {boleto.estado.value}")
            elif opcion == "6":
                usuario_id = int(_input("Usuario id", "1"))
                ids = [int(x) for x in _input("Boletos ids (separados por coma)", "1").split(",")]
                metodo = _input("Método (EFECTIVO/TRANSFERENCIA/TARJETA/PSE)", "EFECTIVO")
                compra, pago, comprobante = api.post_compras(
                    ComprarRequest(usuario_id, ids, metodo)
                )
                print(
                    f"Compra #{compra.id}: ${compra.total:,.0f} {compra.estado.value} | "
                    f"pago {pago.estado.value} | {comprobante.codigo_qr if comprobante else 'sin comprobante'}"
                )
            elif opcion == "7":
                rifa_id = int(_input("Rifa id", "1"))
                sorteo = api.post_sorteo(rifa_id)
                print(f"Ganador: boleto id={sorteo.ganador_boleto_id}")
            elif opcion == "8":
                rifa_id = int(_input("Rifa id", "1"))
                print(api.get_reporte(rifa_id).exportar())
            elif opcion == "9":
                pendientes = api.get_pagos_pendientes()
                print("Pagos pendientes:", [p.id for p in pendientes] or "ninguno")
                if pendientes:
                    pago_id = int(_input("Pago id a aprobar", str(pendientes[0].id)))
                    api.post_pago_aprobar(pago_id)
                    print(f"Pago #{pago_id} aprobado")
            elif opcion == "10":
                compra = api.post_compras_cancelar(int(_input("Compra id", "1")))
                print(f"Compra #{compra.id} anulada")
            elif opcion == "0":
                break
            else:
                print("Opción no válida")
        except (ErrorRifa, ValueError) as exc:
            print(f"Error: {exc}")
        except (EOFError, KeyboardInterrupt):
            print("\nHasta luego")
            break
