"""Genera una presentación PowerPoint (.pptx) editable a partir de DIAPOSITIVAS.md.

No es una imagen: son diapositivas nativas con título + viñetas + código que se
pueden reordenar y editar en PowerPoint. Estilo acorde al proyecto.

    python scripts/generar_pptx.py            # usa presentacion/DIAPOSITIVAS.md
    python scripts/generar_pptx.py entrada.md salida.pptx

Requiere `python-pptx` SOLO para generar el artefacto:
    pip install python-pptx        (la app sigue sin dependencias)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

try:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Inches, Pt
except ModuleNotFoundError:  # pragma: no cover
    print(
        "Falta python-pptx para GENERAR el .pptx.\n"
        "  python -m pip install python-pptx\n"
        "La aplicación no necesita esta librería para funcionar."
    )
    raise SystemExit(1)

RAIZ = Path(__file__).resolve().parents[1]
POR_DEFECTO = RAIZ / "presentacion" / "DIAPOSITIVAS.md"

MORADO = RGBColor(0x6D, 0x28, 0xD9)
MORADO_OSCURO = RGBColor(0x4C, 0x1D, 0x95)
MORADO_SUAVE = RGBColor(0xE9, 0xD5, 0xFF)
TEXTO = RGBColor(0x3B, 0x33, 0x45)
GRIS = RGBColor(0x6B, 0x64, 0x79)
CREMA = RGBColor(0xFA, 0xF7, 0xFF)
ROSA = RGBColor(0xFF, 0xC8, 0xDD)

RE_COMENTARIO = re.compile(r"<!--.*?-->", re.DOTALL)
RE_FRONTMATTER = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.DOTALL)
RE_SECCION = re.compile(r"<!--\s*SECCIÓN\s*(.*?)-->", re.IGNORECASE)


def _limpiar_inline(texto: str) -> str:
    texto = RE_COMENTARIO.sub("", texto)
    texto = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", texto)
    texto = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", texto)
    texto = re.sub(r"(\*\*|__)(.*?)\1", r"\2", texto)
    texto = re.sub(r"(?<![\w*])(\*|_)(.*?)\1(?![\w*])", r"\2", texto)
    texto = texto.replace("`", "")
    return texto.strip()


def parsear_slides(markdown: str) -> list[dict]:
    """Split en `---`, convierte tablas a viñetas, conserva bloques de código."""
    texto = markdown.replace("\r\n", "\n")
    texto = RE_FRONTMATTER.sub("", texto)
    bloques = re.split(r"(?m)^\s*---\s*$", texto)
    slides: list[dict] = []
    seccion_actual = ""
    for bloque in bloques:
        m = RE_SECCION.search(bloque)
        if m:
            seccion_actual = m.group(1).strip().rstrip(". ")
        bloque_limpio = RE_COMENTARIO.sub("", bloque)
        lineas = bloque_limpio.split("\n")
        titulo = ""
        cuerpo: list[str] = []
        codigo: list[str] = []
        en_codigo = False
        for linea in lineas:
            if linea.strip().startswith(("```", "~~~")):
                en_codigo = not en_codigo
                continue
            if en_codigo:
                codigo.append(linea)
                continue
            nucleo = linea.strip()
            if not nucleo:
                continue
            # encabezados
            if nucleo.startswith("#"):
                nivel = len(nucleo) - len(nucleo.lstrip("#"))
                texto_encabezado = _limpiar_inline(nucleo.lstrip("#").strip())
                if not titulo and nivel <= 2:
                    titulo = texto_encabezado
                else:
                    cuerpo.append(texto_encabezado)
                continue
            # tablas markdown
            if nucleo.startswith("|") and nucleo.endswith("|"):
                celdas = [c.strip() for c in nucleo.strip("|").split("|")]
                if all(set(c) <= set("-: ") for c in celdas):
                    continue
                cuerpo.append("  ·  ".join(_limpiar_inline(c) for c in celdas if c))
                continue
            # listas / citas
            nucleo = re.sub(r"^\s*[-*+]\s+", "", nucleo)
            nucleo = re.sub(r"^\s*\d+\.\s+", "", nucleo)
            nucleo = re.sub(r"^\s*>\s?", "", nucleo)
            if nucleo:
                cuerpo.append(_limpiar_inline(nucleo))
        if not titulo and not cuerpo and not codigo:
            continue
        lead = "_class: lead" in bloque or titulo.startswith("🅰️ Sección") or titulo.startswith("🅱️ Sección") \
            or titulo.startswith("🅲 Sección") or titulo.startswith("🅳 Sección") or "Sección" in titulo
        slides.append({"titulo": titulo, "cuerpo": cuerpo, "codigo": "\n".join(codigo).strip("\n"),
                       "seccion": seccion_actual, "lead": lead})
    return slides


def _caja(slide, izq, sup, ancho, alto, texto, *, tamano, color, negrita=False, alinear=PP_ALIGN.LEFT, espaciado=6):
    caja = slide.shapes.add_textbox(izq, sup, ancho, alto)
    tf = caja.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = Inches(0.0)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    parrafo = tf.paragraphs[0]
    parrafo.alignment = alinear
    parrafo.space_after = Pt(espaciado)
    run = parrafo.add_run()
    run.text = texto
    run.font.size = Pt(tamano)
    run.font.bold = negrita
    run.font.color.rgb = color
    run.font.name = "Segoe UI"
    return caja


def _fondo(slide, color):
    fondo = slide.background
    fondo.fill.solid()
    fondo.fill.fore_color.rgb = color


def _cuerpo_con_viñetas(slide, izq, sup, ancho, alto, lineas, tamano=18, color=TEXTO):
    caja = slide.shapes.add_textbox(izq, sup, ancho, alto)
    tf = caja.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = Inches(0.05)
    for i, linea in enumerate(lineas):
        parrafo = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        parrafo.level = 0
        parrafo.space_after = Pt(8)
        # viñeta
        parrafo.alignment = PP_ALIGN.LEFT
        run = parrafo.add_run()
        run.text = "•  " + linea
        run.font.size = Pt(tamano)
        run.font.color.rgb = color
        run.font.name = "Segoe UI"
    return caja


def _rect(slide, izq, sup, ancho, alto, *, fill=None, linea=None, redondo=False):
    """Rectángulo (tarjeta/franja)."""
    tipo = MSO_SHAPE.ROUNDED_RECTANGLE if redondo else MSO_SHAPE.RECTANGLE
    forma = slide.shapes.add_shape(tipo, izq, sup, ancho, alto)
    forma.shadow.inherit = False
    if fill is not None:
        forma.fill.solid()
        forma.fill.fore_color.rgb = fill
    else:
        forma.fill.background()
    if linea is not None:
        forma.line.color.rgb = linea
        forma.line.width = Pt(1)
    else:
        forma.line.fill.background()
    return forma


def construir_pptx(slides: list[dict], destino: Path) -> None:
    """Diseño con fondo suave, franja, tarjeta, acento y pie numerado."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    layout_blanco = prs.slide_layouts[6]
    ANCHO, ALTO = prs.slide_width, prs.slide_height
    margen = Inches(0.55)
    total = len(slides)
    FONDO = RGBColor(0xFA, 0xF7, 0xFF)
    CARD = RGBColor(0xFF, 0xFF, 0xFF)
    ACENTO = RGBColor(0x6D, 0x28, 0xD9)
    BORDE = RGBColor(0xE9, 0xD5, 0xFF)
    PIE = RGBColor(0xF3, 0xED, 0xFF)

    for indice, datos in enumerate(slides, 1):
        slide = prs.slides.add_slide(layout_blanco)

        if datos["lead"]:
            _fondo(slide, RGBColor(0xE9, 0xD5, 0xFF))
            _rect(slide, 0, 0, ANCHO, Inches(0.12), fill=ACENTO)
            _rect(slide, 0, ALTO - Inches(0.12), ANCHO, Inches(0.12), fill=ACENTO)
            if datos["seccion"]:
                _caja(slide, margen, Inches(0.5), ANCHO - 2 * margen, Inches(0.4),
                      datos["seccion"].upper(), tamano=12, color=ACENTO, negrita=True,
                      alinear=PP_ALIGN.CENTER)
            _caja(slide, margen, Inches(1.5), ANCHO - 2 * margen, Inches(1.4),
                  datos["titulo"] or " ", tamano=40, color=MORADO_OSCURO, negrita=True,
                  alinear=PP_ALIGN.CENTER)
            _rect(slide, ANCHO / 2 - Inches(0.7), Inches(3.05), Inches(1.4), Inches(0.06), fill=ACENTO)
            if datos["cuerpo"]:
                _caja(slide, margen + Inches(0.6), Inches(3.3), ANCHO - 2 * margen - Inches(1.2), Inches(2.0),
                      "\n".join(datos["cuerpo"][:8]), tamano=18, color=TEXTO, alinear=PP_ALIGN.CENTER)
            _caja(slide, margen, ALTO - Inches(0.55), ANCHO - 2 * margen, Inches(0.3),
                  "Rifa App · POO 4 capas", tamano=10, color=GRIS, alinear=PP_ALIGN.CENTER)
            continue

        # ---- diapositiva de contenido --------------------------------------
        _fondo(slide, FONDO)
        _rect(slide, 0, 0, ANCHO, Inches(0.10), fill=ACENTO)                       # franja superior
        _rect(slide, Inches(0.0), Inches(0.10), Inches(0.10), ALTO - Inches(0.10), fill=ACENTO)  # barra lateral

        if datos["seccion"]:
            _caja(slide, margen + Inches(0.15), Inches(0.28), ANCHO - 2 * margen, Inches(0.35),
                  datos["seccion"].upper(), tamano=11, color=ACENTO, negrita=True)

        titulo_y = Inches(0.68)
        _caja(slide, margen + Inches(0.15), titulo_y, ANCHO - 2 * margen, Inches(0.75),
              datos["titulo"] or " ", tamano=30, color=MORADO_OSCURO, negrita=True)
        _rect(slide, margen + Inches(0.15), titulo_y + Inches(0.82), Inches(1.6), Inches(0.05), fill=ACENTO)

        # tarjeta de contenido
        card_y = Inches(1.78)
        pie_y = ALTO - Inches(0.55)
        card_h = pie_y - card_y - Inches(0.15)
        card_x = margen + Inches(0.15)
        card_w = ANCHO - 2 * margen - Inches(0.15)
        _rect(slide, card_x, card_y, card_w, card_h, fill=CARD, linea=BORDE, redondo=True)

        lineas = datos["cuerpo"]
        inner_x = card_x + Inches(0.25)
        inner_w = card_w - Inches(0.5)
        inner_y = card_y + Inches(0.18)
        inner_h = card_h - Inches(0.36)

        # si hay mucho contenido, dos columnas
        if len(lineas) >= 12 and not datos["codigo"]:
            mitad = (len(lineas) + 1) // 2
            col_w = (inner_w - Inches(0.4)) / 2
            _cuerpo_con_viñetas(slide, inner_x, inner_y, col_w, inner_h, lineas[:mitad][:16], tamano=15)
            _cuerpo_con_viñetas(slide, inner_x + col_w + Inches(0.4), inner_y, col_w, inner_h,
                                lineas[mitad:][:16], tamano=15)
        elif lineas:
            _cuerpo_con_viñetas(slide, inner_x, inner_y, inner_w, inner_h, lineas[:16], tamano=16)

        # bloque de código dentro de la tarjeta (abajo) si existe
        if datos["codigo"]:
            altura_codigo = Inches(1.05)
            _rect(slide, inner_x, inner_y + inner_h - altura_codigo, inner_w, altura_codigo,
                  fill=RGBColor(0x21, 0x1A, 0x33), redondo=True)
            _caja(slide, inner_x + Inches(0.15), inner_y + inner_h - altura_codigo + Inches(0.08),
                  inner_w - Inches(0.3), altura_codigo - Inches(0.12),
                  datos["codigo"][:700], tamano=11, color=MORADO_SUAVE)

        # pie numerado
        _rect(slide, 0, pie_y, ANCHO, Inches(0.55), fill=PIE)
        _caja(slide, margen, pie_y + Inches(0.12), Inches(4.0), Inches(0.3),
              "🎟️ Rifa App · POO 4 capas · v2.1", tamano=9, color=GRIS)
        _caja(slide, ANCHO - margen - Inches(4.0), pie_y + Inches(0.12), Inches(4.0), Inches(0.3),
              f"{datos['seccion'] or ''}   {indice}/{total}".strip(), tamano=9, color=GRIS,
              alinear=PP_ALIGN.RIGHT)

    prs.save(str(destino))
    print(f"PowerPoint generado: {destino} ({total} diapositivas)")


def construir_html(slides: list[dict], destino: Path) -> None:
    """Emite una presentación HTML offline desde la misma fuente Markdown."""
    import html as _html

    def esc(texto: str) -> str:
        return _html.escape(texto, quote=True)

    plantilla = """<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Rifa App — Presentación</title>
<style>
:root{--morado:#7C5CBF;--morado-dark:#6D28D9;--bg:#FAF7FF;--text:#3B3345;--muted:#8B8399;--borde:#E6DFF7}
*{box-sizing:border-box}body{margin:0;font-family:'Segoe UI',system-ui,Arial,sans-serif;background:var(--bg);color:var(--text);overflow:hidden}
.barra{position:fixed;top:0;left:0;height:5px;background:linear-gradient(90deg,var(--morado),#db2777);z-index:10;transition:width .25s}
.slide{position:absolute;inset:0;display:none;flex-direction:column;justify-content:center;padding:6vh 7vw;overflow:auto}
.slide.activa{display:flex;animation:e .25s ease}@keyframes e{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.slide.lead{align-items:center;text-align:center;background:linear-gradient(135deg,#ede9fe,#e9d5ff 45%,#ffc8dd)}
h1{color:var(--morado-dark);font-size:clamp(1.7rem,3.6vw,2.7rem);margin:.15em 0}
h2{color:var(--morado-dark);font-size:clamp(1.25rem,2.4vw,1.9rem);margin:.25em 0 .4em;padding-bottom:.3em;border-bottom:3px solid var(--morado)}
.eyebrow{color:var(--morado);font-weight:800;font-size:.78rem;letter-spacing:.12em;margin-bottom:6px}
p,li{font-size:clamp(.95rem,1.45vw,1.15rem);line-height:1.55}
code{background:#EDE9FE;padding:1px 6px;border-radius:6px;font-size:.88em}
pre{background:#211a33;color:#e9d5ff;border-radius:12px;padding:14px;overflow:auto;font-size:.82rem;line-height:1.45;white-space:pre-wrap;margin-top:12px}
ul{margin:.3em 0;padding-left:1.15em}.muted{color:var(--muted)}
.slide:not(.lead){border-left:8px solid var(--morado-dark);padding-left:calc(7vw - 8px)}
.slide:not(.lead)::before{content:"";position:absolute;top:0;left:0;right:0;height:8px;background:linear-gradient(90deg,var(--morado-dark),#db2777)}
.card{background:#fff;border:1.5px solid #E9D5FF;border-radius:16px;padding:20px 24px;margin-top:12px;flex:1;overflow:auto;box-shadow:0 8px 26px rgba(109,40,217,.07)}
.card ul{margin:.1em 0}
.card pre{background:#211a33}
.footer{position:fixed;bottom:0;left:0;right:0;display:flex;justify-content:space-between;align-items:center;padding:9px 16px;font-size:.78rem;color:var(--muted);background:rgba(250,247,255,.88);border-top:1px solid var(--borde)}
button{border:1px solid var(--borde);background:#fff;color:var(--morado-dark);border-radius:10px;padding:5px 11px;cursor:pointer;font-weight:600}.nav{display:flex;gap:7px}
@media print{.footer,.barra{display:none}.slide{position:relative;display:flex!important;page-break-after:always;min-height:100vh}body{overflow:auto}}
</style></head><body><div class="barra" id="progreso"></div><main id="slides">
__SLIDES__
</main><div class="footer"><span>🎟️ Rifa App · POO 4 capas · v2.1</span><span><span id="c">1</span>/<span id="t"></span></span><span class="nav"><button onclick="ir(-1)">◀</button><button onclick="ir(1)">▶</button><button onclick="window.print()">🖨️</button></span></div>
<script>
let actual=0;const total=document.querySelectorAll('.slide').length;document.getElementById('t').textContent=total;
function pintar(){document.querySelectorAll('.slide').forEach((s,i)=>s.classList.toggle('activa',i===actual));document.getElementById('c').textContent=actual+1;document.getElementById('progreso').style.width=(actual/(total-1)*100)+'%';history.replaceState(null,'','#'+(actual+1));}
function ir(d){actual=Math.max(0,Math.min(total-1,actual+d));pintar();}
document.addEventListener('keydown',e=>{if(['ArrowRight','PageDown',' '].includes(e.key)){e.preventDefault();ir(1);}else if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();ir(-1);}else if(e.key==='Home')ir(-total);else if(e.key==='End')ir(total);});
let x=null;document.addEventListener('touchstart',e=>x=e.touches[0].clientX);document.addEventListener('touchend',e=>{if(x===null)return;const d=e.changedTouches[0].clientX-x;if(Math.abs(d)>40)ir(d<0?1:-1);x=null;});
const n=parseInt((location.hash||'').slice(1),10);if(!isNaN(n))actual=Math.max(0,Math.min(total-1,n-1));pintar();
</script></body></html>"""

    partes: list[str] = []
    for d in slides:
        clase = "slide lead" if d["lead"] else "slide"
        eyebrow = f'<div class="eyebrow">{esc(d["seccion"].upper())}</div>' if d["seccion"] else ""
        titulo = f"<h1>{esc(d['titulo'] or ' ')}</h1>" if d["lead"] else f"<h2>{esc(d['titulo'] or ' ')}</h2>"
        if d["cuerpo"]:
            if d["lead"]:
                cuerpo = "<p>" + "<br>".join(esc(l) for l in d["cuerpo"][:8]) + "</p>"
            else:
                cuerpo = "<ul>" + "".join(f"<li>{esc(l)}</li>" for l in d["cuerpo"][:18]) + "</ul>"
        else:
            cuerpo = ""
        codigo = f"<pre>{esc(d['codigo'][:1500])}</pre>" if d["codigo"] else ""
        if d["lead"]:
            partes.append(f'<section class="{clase}">{eyebrow}{titulo}{cuerpo}{codigo}</section>')
        else:
            partes.append(f'<section class="{clase}">{eyebrow}{titulo}<div class="card">{cuerpo}{codigo}</div></section>')

    destino.write_text(plantilla.replace("__SLIDES__", "\n".join(partes)), encoding="utf-8")
    print(f"HTML offline generado: {destino} ({len(slides)} diapositivas)")


def main(argv: list[str]) -> int:
    entrada = Path(argv[0]) if len(argv) >= 1 else POR_DEFECTO
    salida = Path(argv[1]) if len(argv) >= 2 else entrada.with_suffix(".pptx")
    if not entrada.is_file():
        print(f"No existe {entrada}")
        return 1
    slides = parsear_slides(entrada.read_text(encoding="utf-8"))
    construir_pptx(slides, salida)
    construir_html(slides, entrada.with_suffix(".html"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
