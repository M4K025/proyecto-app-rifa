"""Entidades Reporte y Comprobante (salidas del sistema)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime

from .enums import TipoReporte


@dataclass
class Reporte:
    id: int
    rifa_id: int
    tipo: TipoReporte = TipoReporte.RECAUDACION
    fecha_generacion: datetime = field(default_factory=datetime.now)
    contenido: str = ""

    def generar(self, resumen: dict[str, object]) -> None:
        """Guarda el resumen como JSON legible por humanos y por la API."""
        self.contenido = json.dumps(resumen, ensure_ascii=False, default=str)
        self.fecha_generacion = datetime.now()

    def resumen(self) -> dict[str, object]:
        try:
            value = json.loads(self.contenido)
            return value if isinstance(value, dict) else {}
        except (ValueError, TypeError):
            return {}

    def exportar(self) -> str:
        datos = self.resumen()
        lineas = [f"[{self.tipo.value}] Rifa {self.rifa_id}",
                  f"Generado: {self.fecha_generacion:%Y-%m-%d %H:%M}"]
        lineas += [f"  {k}: {v}" for k, v in datos.items()]
        return "\n".join(lineas)


@dataclass
class Comprobante:
    id: int
    compra_id: int
    codigo_qr: str = ""
    fecha_emision: datetime = field(default_factory=datetime.now)
    anulado: bool = False
    numero: str = ""              # recibo secuencial R-000001
    total: float = 0.0
    moneda: str = "COP"
    rifa_titulo: str = ""
    emitido_a: str = ""
    metodo_pago: str = ""
    boletos_json: str = ""        # snapshot de los boletos en el momento de emisión
    pago_id: int | None = None

    def enviar_por_correo(self, destino: str) -> str:
        """Simula el envío. En producción se sustituiría por SMTP/servicio real."""
        return f"Comprobante {self.codigo_qr} enviado a {destino}"

    def boletos(self) -> list[dict]:
        try:
            value = json.loads(self.boletos_json) if self.boletos_json else []
            return value if isinstance(value, list) else []
        except (ValueError, TypeError):
            return []
