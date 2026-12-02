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
                if nivel == 1 and not titulo:
                    titulo = texto_encabezado
                else:
                    cuerpo.append(texto_encabezado)
                continue
            # tablas markdown
            if nucleo.startswith("|") and nucleo.endswith("|"):
                celdas = [c.strip() for c in nucleo.strip("|").split("|")]
                if all(set(c) <= set("-: ") for c in celdas):
                    continue
                cuerpo.append("  ·  ".join(c for c in celdas if c))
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


def construir_pptx(slides: list[dict], destino: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    layout_blanco = prs.slide_layouts[6]
    ANCHO, ALTO = prs.slide_width, prs.slide_height

    for datos in slides:
        slide = prs.slides.add_slide(layout_blanco)
        _fondo(slide, CREMA if datos["lead"] else RGBColor(0xFF, 0xFF, 0xFF))
        margen = Inches(0.7)

        if datos["seccion"]:
            _caja(slide, margen, Inches(0.35), ANCHO - 2 * margen, Inches(0.4),
                  datos["seccion"].upper(), tamano=11, color=MORADO, negrita=True)

        titulo_y = Inches(0.8) if datos["seccion"] else Inches(0.55)
        _caja(slide, margen, titulo_y, ANCHO - 2 * margen, Inches(1.1),
              datos["titulo"] or " ", tamano=34 if datos["lead"] else 26,
              color=MORADO_OSCURO, negrita=True,
              alinear=PP_ALIGN.CENTER if datos["lead"] else PP_ALIGN.LEFT)

        cuerpo_y = titulo_y + Inches(1.25)
        cuerpo_alto = ALTO - cuerpo_y - Inches(0.6)
        lineas = datos["cuerpo"]
        if datos["lead"] and not lineas:
            # diapositiva de sección: subtítulo centrado
            pass
        if lineas:
            ancho_lineas = ANCHO - 2 * margen
            if datos["lead"]:
                _caja(slide, margen, cuerpo_y, ancho_lineas, cuerpo_alto, "\n".join(lineas[:6]),
                      tamano=18, color=TEXTO, alinear=PP_ALIGN.CENTER)
            else:
                _cuerpo_con_viñetas(slide, margen, cuerpo_y, ancho_lineas, cuerpo_alto,
                                    lineas[:14], tamano=18)
        if datos["codigo"]:
            _caja(slide, margen, ALTO - Inches(1.5), ANCHO - 2 * margen, Inches(1.0),
                  datos["codigo"][:900], tamano=12, color=MORADO_OSCURO)


    prs.save(str(destino))
    print(f"PowerPoint generado: {destino} ({len(slides)} diapositivas)")


def main(argv: list[str]) -> int:
    entrada = Path(argv[0]) if len(argv) >= 1 else POR_DEFECTO
    salida = Path(argv[1]) if len(argv) >= 2 else entrada.with_suffix(".pptx")
    if not entrada.is_file():
        print(f"No existe {entrada}")
        return 1
    slides = parsear_slides(entrada.read_text(encoding="utf-8"))
    construir_pptx(slides, salida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
