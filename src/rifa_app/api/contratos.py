"""DTOs de la API y catálogo de endpoints (documentación viva)."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..back.dominio.enums import MetodoPago
from ..configuracion import META_POR_DEFECTO

# (método, ruta, descripción, rol requerido o None)
ENDPOINTS: tuple[tuple[str, str, str, str | None], ...] = (
    ("GET", "/", "Aplicación web", None),
    ("GET", "/api/salud", "Health check", None),
    ("POST", "/api/usuarios", "Registrar usuario", None),
    ("POST", "/api/auth/login", "Iniciar sesión (token Bearer)", None),
    ("GET", "/api/rifas", "Listar rifas activas", None),
    ("POST", "/api/rifas", "Crear rifa con boletos y meta", "ORGANIZADOR"),
    ("GET", "/api/rifas/{id}/boletos", "Tablero de números", None),
    ("POST", "/api/boletos/{id}/apartar", "Apartar boleto", None),
    ("POST", "/api/compras", "Comprar boletos (reserva + pago)", None),
    ("GET", "/api/compras", "Listar compras", None),
    ("POST", "/api/compras/{id}/cancelar", "Anular y reembolsar compra", None),
    ("GET", "/api/pagos/pendientes", "Pagos pendientes", "ORGANIZADOR"),
    ("POST", "/api/pagos/{id}/aprobar", "Aprobar pago", "ORGANIZADOR"),
    ("POST", "/api/pagos/{id}/rechazar", "Rechazar pago", "ORGANIZADOR"),
    ("POST", "/api/sorteos", "Realizar sorteo", "ORGANIZADOR"),
    ("GET", "/api/reportes?rifa={id}", "Reporte de recaudación", "ORGANIZADOR"),
)


@dataclass
class CrearRifaRequest:
    titulo: str
    precio_boleto: float
    cantidad_boletos: int
    objetivo: float = META_POR_DEFECTO
    descripcion: str = ""
    premio_nombre: str = ""
    fecha_inicio: str | None = None
    fecha_fin: str | None = None


@dataclass
class ApartarRequest:
    boleto_id: int
    comprador_id: int


@dataclass
class ComprarRequest:
    usuario_id: int
    boleto_ids: list[int]
    metodo: MetodoPago = MetodoPago.EFECTIVO
    auto_aprobar: bool = True


@dataclass
class RegistrarRequest:
    nombre: str
    correo: str
    contrasena: str
    rol: str = "CLIENTE"
    telefono: str = ""
    documento: str = ""


@dataclass
class LoginRequest:
    correo: str
    contrasena: str
