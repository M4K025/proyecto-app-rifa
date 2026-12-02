"""Renderizado del recibo autogenerado: HTML imprimible + texto + JSON."""

from __future__ import annotations

import html

from ..back.dominio import Comprobante
from .dinero import formato_cop

CSS = """
*{box-sizing:border-box}
body{margin:0;font-family:'Segoe UI',system-ui,Arial,sans-serif;color:#221c33;background:#f4f1fb;padding:24px}
.recibo{max-width:680px;margin:0 auto;background:#fff;border:2px solid #6d28d9;border-radius:16px;overflow:hidden;box-shadow:0 8px 30px rgba(109,40,217,.12)}
.enc{background:linear-gradient(135deg,#7c5cbf,#5b21b6);color:#fff;padding:22px 28px}
.enc h1{margin:0;font-size:1.4rem}
.enc p{margin:4px 0 0;opacity:.9;font-size:.9rem}
.cuerpo{padding:24px 28px}
.fila{display:flex;justify-content:space-between;border-bottom:1px dashed #e3dcf5;padding:8px 0;font-size:.95rem}
.fila span:last-child{font-weight:600}
.total{font-size:1.3rem;color:#5b21b6;margin-top:14px;border-top:2px solid #6d28d9;padding-top:12px}
.boletas{margin:10px 0;padding:0;list-style:none;font-size:.9rem;color:#4b4360}
.boletas li{padding:3px 0}
.anulado{background:#fee2e2;color:#b91c1c;text-align:center;font-weight:800;padding:8px;margin-top:12px;border-radius:10px}
.codigo{font-family:ui-monospace,Consolas,monospace;background:#f3edff;border-radius:8px;padding:10px;word-break:break-all;font-size:.85rem;margin-top:12px}
.pie{color:#7d7590;font-size:.8rem;margin-top:16px;text-align:center}
@media print{body{background:#fff;padding:0}.recibo{border:0;box-shadow:none}.noprint{display:none}}
button.noprint{margin:14px 0;background:#6d28d9;color:#fff;border:0;border-radius:10px;padding:10px 18px;font-weight:700;cursor:pointer}
"""


def render_txt(c: Comprobante) -> str:
    lineas = [
        "RECIBO / COMPROBANTE DE COMPRA",
        "=" * 38,
        f"Recibo:      {c.numero or 'R-' + str(c.id).zfill(6)}",
        f"Código:      {c.codigo_qr}",
        f"Fecha:       {c.fecha_emision:%Y-%m-%d %H:%M}",
        f"Estado:      {'ANULADO' if c.anulado else 'VÁLIDO'}",
        f"Rifa:        {c.rifa_titulo}",
        f"Comprador:   {c.emitido_a}",
        f"Compra:      #{c.compra_id}",
        f"Método pago: {c.metodo_pago}",
        "",
        "Boletos:",
    ]
    for b in c.boletos():
        lineas.append(f"  #{str(b.get('numero', '?')).zfill(2)}  {formato_cop(b.get('precio', 0))}")
    lineas += [
        "",
        f"TOTAL PAGADO: {formato_cop(c.total)} {c.moneda}",
        "",
        f"Verificar en: /api/comprobantes/{c.id}  ·  código {c.codigo_qr}",
        "Comprobante autogenerado por Rifa App.",
    ]
    return "\n".join(lineas)


def render_html(c: Comprobante) -> str:
    boletos = "".join(
        f"<li>Boleto <b>#{html.escape(str(b.get('numero', '?')).zfill(2))}</b> — {formato_cop(b.get('precio', 0))}</li>"
        for b in c.boletos()
    )
    estado = "ANULADO" if c.anulado else "VÁLIDO"
    anulado = '<div class="anulado">RECIBO ANULADO</div>' if c.anulado else ""
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Recibo {html.escape(c.numero or 'R-' + str(c.id).zfill(6))}</title><style>{CSS}</style></head>
<body><div class="recibo">
  <div class="enc"><h1>🎟️ Rifa App — Recibo de compra</h1><p>Comprobante autogenerado · {html.escape(c.moneda)}</p></div>
  <div class="cuerpo">
    <div class="fila"><span>Recibo</span><span>{html.escape(c.numero or 'R-' + str(c.id).zfill(6))}</span></div>
    <div class="fila"><span>Fecha</span><span>{c.fecha_emision:%Y-%m-%d %H:%M}</span></div>
    <div class="fila"><span>Estado</span><span>{estado}</span></div>
    <div class="fila"><span>Rifa</span><span>{html.escape(c.rifa_titulo)}</span></div>
    <div class="fila"><span>Comprador</span><span>{html.escape(c.emitido_a)}</span></div>
    <div class="fila"><span>Compra</span><span>#{c.compra_id}</span></div>
    <div class="fila"><span>Método de pago</span><span>{html.escape(c.metodo_pago)}</span></div>
    <ul class="boletas">{boletos}</ul>
    <div class="fila total"><span>TOTAL PAGADO</span><span>{formato_cop(c.total)} {html.escape(c.moneda)}</span></div>
    <div class="codigo"><b>Código de verificación:</b><br>{html.escape(c.codigo_qr)}</div>
    {anulado}
    <button class="noprint" onclick="window.print()">🖨️ Imprimir / Guardar como PDF</button>
    <div class="pie">Verifique este recibo contra GET /api/comprobantes/{c.id} · Comprobante generado automáticamente por Rifa App.</div>
  </div>
</div></body></html>"""
