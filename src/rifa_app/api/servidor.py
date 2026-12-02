"""Servidor HTTP JSON con la librería estándar (sin dependencias).

Expone la fachada ``Api`` por REST, sirve el frontend web y traduce errores
de dominio a códigos HTTP. Es un servidor real: se puede probar con curl,
Postman o el navegador, no es una simulación.
"""

from __future__ import annotations

import json
import re
import traceback
from dataclasses import fields, is_dataclass
from datetime import date, datetime
from enum import Enum
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .. import __version__
from ..configuracion import (
    ARCHIVOS_PUBLICOS,
    HOST,
    ORIGENES_PERMITIDOS,
    PUERTO,
    RUTA_WEB,
)
from ..errores import (
    Conflicto,
    ErrorRifa,
    ErrorValidacion,
    NoAutorizado,
    NoEncontrado,
)
from .controladores import Api
from .contratos import (
    ApartarRequest,
    ComprarRequest,
    CrearRifaRequest,
    LoginRequest,
    RegistrarRequest,
)
from .seguridad import crear_token, verificar_token
from ..util.recibo import render_html, render_txt


def a_json(obj: Any) -> Any:
    """Serializa dataclasses, enums y fechas a tipos JSON nativos."""
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if is_dataclass(obj) and not isinstance(obj, type):
        return {campo.name: a_json(getattr(obj, campo.name)) for campo in fields(obj)}
    if isinstance(obj, dict):
        return {str(clave): a_json(valor) for clave, valor in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [a_json(item) for item in obj]
    return obj


RUTAS: tuple[tuple[str, re.Pattern[str], str, str | None], ...] = (
    ("GET", re.compile(r"^/$"), "_raiz", None),
    ("GET", re.compile(r"^/(index\.html|styles\.css|app\.js|favicon\.svg)$"), "_estatico", None),
    ("GET", re.compile(r"^/api/salud$"), "_salud", None),
    ("POST", re.compile(r"^/api/usuarios$"), "_registrar", None),
    ("POST", re.compile(r"^/api/auth/login$"), "_login", None),
    ("GET", re.compile(r"^/api/auth/me$"), "_yo", None),
    ("GET", re.compile(r"^/api/usuarios$"), "_usuarios", None),
    ("GET", re.compile(r"^/api/rifas$"), "_rifas", None),
    ("POST", re.compile(r"^/api/rifas$"), "_crear_rifa", "ORGANIZADOR"),
    ("GET", re.compile(r"^/api/rifas/(\d+)/boletos$"), "_tablero", None),
    ("POST", re.compile(r"^/api/boletos/(\d+)/apartar$"), "_apartar", None),
    ("POST", re.compile(r"^/api/boletos/(\d+)/comprar$"), "_comprar_un_boleto", None),
    ("POST", re.compile(r"^/api/compras$"), "_comprar", None),
    ("GET", re.compile(r"^/api/compras$"), "_compras", None),
    ("POST", re.compile(r"^/api/compras/(\d+)/cancelar$"), "_cancelar", None),
    ("GET", re.compile(r"^/api/pagos/pendientes$"), "_pagos_pendientes", "ORGANIZADOR"),
    ("POST", re.compile(r"^/api/pagos/(\d+)/aprobar$"), "_pago_aprobar", "ORGANIZADOR"),
    ("POST", re.compile(r"^/api/pagos/(\d+)/rechazar$"), "_pago_rechazar", "ORGANIZADOR"),
    ("POST", re.compile(r"^/api/sorteos$"), "_sorteo", "ORGANIZADOR"),
    ("GET", re.compile(r"^/api/reportes$"), "_reporte", "ORGANIZADOR"),
    ("GET", re.compile(r"^/api/ingresos\.csv$"), "_ingresos_csv", "ORGANIZADOR"),
    ("GET", re.compile(r"^/api/ingresos$"), "_ingresos", "ORGANIZADOR"),
    ("GET", re.compile(r"^/api/comprobantes/(\d+)/recibo\.html$"), "_recibo_html", None),
    ("GET", re.compile(r"^/api/comprobantes/(\d+)/recibo\.txt$"), "_recibo_txt", None),
    ("GET", re.compile(r"^/api/comprobantes/(\d+)$"), "_comprobante", None),
    ("GET", re.compile(r"^/api/comprobantes$"), "_comprobantes", None),
)

TIPOS_CONTENIDO = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
}


class ManejadorRifa(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = f"RifaApp/{__version__}"

    @property
    def api(self) -> Api:
        return self.server.api  # type: ignore[attr-defined]

    # -- infraestructura HTTP --------------------------------------------------
    def _cabeceras(self, tipo: str, longitud: int) -> None:
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(longitud))
        self.send_header("Access-Control-Allow-Origin", self.server.origenes)  # type: ignore[attr-defined]
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def _json(self, datos: Any, codigo: int = 200) -> None:
        cuerpo = json.dumps(a_json(datos), ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Access-Control-Allow-Origin", self.server.origenes)  # type: ignore[attr-defined]
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _texto(self, tipo: str, cuerpo: str, codigo: int = 200) -> None:
        datos = cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo + "; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Access-Control-Allow-Origin", self.server.origenes)  # type: ignore[attr-defined]
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(datos)

    def _archivo(self, nombre: str) -> None:
        if nombre not in ARCHIVOS_PUBLICOS:
            raise NoEncontrado("archivo no encontrado")
        ruta: Path = RUTA_WEB / nombre
        if not ruta.is_file():
            raise NoEncontrado("archivo no encontrado")
        cuerpo = ruta.read_bytes()
        self._cabeceras(TIPOS_CONTENIDO.get(ruta.suffix, "application/octet-stream"), len(cuerpo))
        self.wfile.write(cuerpo)

    def _cuerpo(self) -> dict[str, Any]:
        longitud = int(self.headers.get("Content-Length") or 0)
        if not longitud:
            return {}
        try:
            datos = json.loads(self.rfile.read(longitud))
        except (ValueError, UnicodeDecodeError) as exc:
            raise ErrorValidacion("JSON inválido") from exc
        if not isinstance(datos, dict):
            raise ErrorValidacion("el cuerpo debe ser un objeto JSON")
        return datos

    def _query(self) -> dict[str, str]:
        return {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}

    def _dto(self, clase: type, datos: dict[str, Any]):
        nombres = {campo.name for campo in fields(clase)}
        desconocidos = set(datos) - nombres
        if desconocidos:
            raise ErrorValidacion(f"campos desconocidos: {sorted(desconocidos)}")
        return clase(**datos)

    # -- autenticación ---------------------------------------------------------
    def _requerir(self, rol: str | None):
        if rol is None:
            return None
        cabecera = self.headers.get("Authorization", "")
        token = cabecera.split(" ", 1)[1] if cabecera.lower().startswith("bearer ") else ""
        usuario_id = verificar_token(token)
        usuario = self.api.get_usuario(usuario_id) if usuario_id else None
        if usuario is None or not usuario.activo:
            raise NoAutorizado("inicie sesión para realizar esta operación")
        if rol == "ORGANIZADOR" and usuario.rol.value not in ("ADMIN", "ORGANIZADOR"):
            raise NoAutorizado("rol insuficiente: se requiere ORGANIZADOR", codigo=403)
        return usuario

    # -- despacho --------------------------------------------------------------
    def _despachar(self, metodo: str) -> None:
        url = urlparse(self.path)
        ruta = url.path
        try:
            for metodo_ruta, patron, nombre, rol in RUTAS:
                if metodo_ruta != metodo:
                    continue
                coincidencia = patron.fullmatch(ruta)
                if not coincidencia:
                    continue
                self._requerir(rol)
                manejador = getattr(self, nombre)
                manejador(*coincidencia.groups())
                return
            raise NoEncontrado(f"ruta {metodo} {ruta} no encontrada")
        except ErrorRifa as exc:
            self._json({"error": str(exc)}, getattr(exc, "codigo", self._codigo(exc)))
        except (ValueError, TypeError, KeyError) as exc:
            self._json({"error": str(exc)}, 400)
        except Exception:  # pragma: no cover - seguridad ante fallos inesperados
            traceback.print_exc()
            self._json({"error": "error interno del servidor"}, 500)

    @staticmethod
    def _codigo(exc: ErrorRifa) -> int:
        if isinstance(exc, NoEncontrado):
            return 404
        if isinstance(exc, Conflicto):
            return 409
        if isinstance(exc, ErrorValidacion):
            return 400
        return 500

    def do_GET(self) -> None:
        self._despachar("GET")

    def do_POST(self) -> None:
        self._despachar("POST")

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", self.server.origenes)  # type: ignore[attr-defined]
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, formato: str, *args: Any) -> None:
        pass  # salida limpia; los errores se imprimen con traceback

    # -- endpoints -------------------------------------------------------------
    def _raiz(self) -> None:
        self._archivo("index.html")

    def _estatico(self, nombre: str) -> None:
        self._archivo(nombre)

    def _salud(self) -> None:
        self._json({"estado": "ok", "version": __version__, "capas": ["FRONTEND", "API", "BACK", "ORM"]})

    def _registrar(self) -> None:
        req = self._dto(RegistrarRequest, self._cuerpo())
        usuario = self.api.registrar(req)
        self._json({"id": usuario.id, "correo": usuario.correo}, 201)

    def _login(self) -> None:
        req = self._dto(LoginRequest, self._cuerpo())
        usuario = self.api.login(req)
        self._json({"token": crear_token(usuario.id), "usuario": a_json(usuario)})

    def _yo(self) -> None:
        cabecera = self.headers.get("Authorization", "")
        token = cabecera.split(" ", 1)[1] if cabecera.lower().startswith("bearer ") else ""
        usuario_id = verificar_token(token)
        if not usuario_id:
            raise NoAutorizado("sin sesión activa")
        self._json(a_json(self.api.get_usuario(usuario_id)))

    def _usuarios(self) -> None:
        usuarios = [
            {"id": u.id, "nombre": u.nombre, "correo": u.correo, "rol": u.rol.value}
            for u in self.api.get_usuarios()
        ]
        self._json(usuarios)

    def _rifas(self) -> None:
        rifas = []
        for rifa in self.api.get_rifas():
            datos = a_json(rifa)
            datos["porcentaje"] = round(rifa.monto_recaudado / rifa.objetivo * 100, 2)
            rifas.append(datos)
        self._json(rifas)

    def _crear_rifa(self) -> None:
        req = self._dto(CrearRifaRequest, self._cuerpo())
        rifa, meta = self.api.post_rifas(req)
        self._json({"rifa": a_json(rifa), "meta": a_json(meta)}, 201)

    def _tablero(self, rifa_id: str) -> None:
        self._json(self.api.get_tablero(int(rifa_id), self._query().get("estado")))

    def _apartar(self, boleto_id: str) -> None:
        datos = self._cuerpo()
        req = ApartarRequest(boleto_id=int(boleto_id), comprador_id=int(datos["comprador_id"]))
        self._json(a_json(self.api.post_apartar(req)))

    def _comprar(self) -> None:
        req = self._dto(ComprarRequest, self._cuerpo())
        compra, pago, comprobante = self.api.post_compras(req)
        self._json(
            {"compra": a_json(compra), "pago": a_json(pago), "comprobante": a_json(comprobante)},
            201,
        )

    def _compras(self) -> None:
        self._json(a_json(self.api.get_compras()))

    def _cancelar(self, compra_id: str) -> None:
        self._json(a_json(self.api.post_compras_cancelar(int(compra_id))))

    def _comprar_un_boleto(self, boleto_id: str) -> None:
        datos = self._cuerpo()
        if datos.get("usuario_id") is None:
            raise ErrorValidacion("usuario_id es obligatorio")
        compra, pago, comprobante = self.api.comprar_un_boleto(
            int(datos["usuario_id"]), int(boleto_id), datos.get("metodo")
        )
        self._json(
            {"compra": a_json(compra), "pago": a_json(pago), "comprobante": a_json(comprobante)},
            201,
        )

    def _pagos_pendientes(self) -> None:
        self._json(a_json(self.api.get_pagos_pendientes()))

    def _pago_aprobar(self, pago_id: str) -> None:
        compra, pago, comprobante = self.api.post_pago_aprobar(int(pago_id))
        self._json(
            {"compra": a_json(compra), "pago": a_json(pago), "comprobante": a_json(comprobante)}
        )

    def _pago_rechazar(self, pago_id: str) -> None:
        compra, pago = self.api.post_pago_rechazar(int(pago_id))
        self._json({"compra": a_json(compra), "pago": a_json(pago)})

    def _sorteo(self) -> None:
        datos = self._cuerpo()
        rifa_id = datos.get("rifa_id")
        if rifa_id is None:
            rifas = self.api.get_rifas()
            if not rifas:
                raise NoEncontrado("no hay rifas para sortear")
            rifa_id = rifas[0].id
        semilla = datos.get("seed")
        self._json(
            a_json(self.api.post_sorteo(int(rifa_id), int(semilla) if semilla is not None else None)),
            201,
        )

    def _ingresos(self) -> None:
        consulta = self._query()
        rifa_id = int(consulta["rifa"]) if consulta.get("rifa") else None
        resumen = self.api.get_ingresos(rifa_id)
        pagos = self.api.get_movimientos_pago(rifa_id, consulta.get("estado"))
        self._json({"resumen": resumen, "pagos": pagos})

    def _ingresos_csv(self) -> None:
        consulta = self._query()
        rifa_id = int(consulta["rifa"]) if consulta.get("rifa") else None
        self._texto("text/csv", self.api.get_ingresos_csv(rifa_id))

    def _comprobantes(self) -> None:
        self._json(a_json(self.api.get_comprobantes()))

    def _comprobante(self, comprobante_id: str) -> None:
        self._json(a_json(self.api.get_comprobante(int(comprobante_id))))

    def _recibo_html(self, comprobante_id: str) -> None:
        self._texto("text/html", render_html(self.api.get_comprobante(int(comprobante_id))))

    def _recibo_txt(self, comprobante_id: str) -> None:
        self._texto("text/plain", render_txt(self.api.get_comprobante(int(comprobante_id))))

    def _reporte(self) -> None:
        consulta = self._query()
        rifas = self.api.get_rifas()
        rifa_id = int(consulta.get("rifa") or (rifas[0].id if rifas else 0))
        reporte = self.api.get_reporte(rifa_id, consulta.get("tipo", "RECAUDACION"))
        self._json({"reporte": a_json(reporte), "resumen": reporte.resumen()})


class ServidorRifa(ThreadingHTTPServer):
    """HTTP concurrente con tokens firmados (sin estado de sesión)."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        api: Api,
        host: str = HOST,
        puerto: int = PUERTO,
        origenes: str = ORIGENES_PERMITIDOS,
    ) -> None:
        self.api = api
        self.origenes = origenes
        super().__init__((host, puerto), ManejadorRifa)

    @property
    def direccion(self) -> str:
        host, puerto = self.server_address[:2]
        return f"http://{host}:{puerto}"


def crear_servidor(api: Api, host: str = HOST, puerto: int = 0, origenes: str = ORIGENES_PERMITIDOS) -> ServidorRifa:
    """Crea el servidor. ``puerto=0`` asigna uno libre (útil en tests)."""
    return ServidorRifa(api, host, puerto, origenes)


def servir(api: Api, host: str = HOST, puerto: int = PUERTO) -> None:
    try:
        servidor = crear_servidor(api, host, puerto)
    except OSError as exc:
        raise SystemExit(
            f"No se puede usar el puerto {puerto} ({exc}).\n"
            f"Pruebe: python rifa.py --servir --puerto 8001"
        ) from exc
    print(f"Rifa App API + web en {servidor.direccion}")
    print("Cuentas demo: organizador@rifa.test / cliente@rifa.test (clave rifa2026)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido")
    finally:
        servidor.server_close()
