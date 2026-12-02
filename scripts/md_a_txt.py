"""Convierte archivos Markdown (.md) a texto plano (.txt).

No usa dependencias. Genera un .txt hermano por cada .md.

    python scripts/md_a_txt.py presentacion docs README.md
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

RE_COMENTARIO_HTML = re.compile(r"<!--.*?-->", re.DOTALL)
RE_FRONTMATTER = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.DOTALL)
RE_ENLACE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
RE_IMG = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
RE_NEGRITA = re.compile(r"(\*\*|__)(.*?)\1")
RE_CURSIVA = re.compile(r"(?<![\w*])(\*|_)(?!\s)(.*?)(?<!\s)\1(?![\w*])")
RE_CODIGO = re.compile(r"`([^`]*)`")
RE_ENCABEZADO = re.compile(r"^\s{0,3}#{1,6}\s*", re.MULTILINE)
RE_CITA = re.compile(r"^\s{0,3}>\s?", re.MULTILINE)
RE_HR = re.compile(r"^\s{0,3}(?:-{3,}|\*{3,}|_{3,})\s*$", re.MULTILINE)
RE_LISTA = re.compile(r"^(\s*)[-*+]\s+", re.MULTILINE)


def md_a_txt(texto: str) -> str:
    texto = texto.replace("\r\n", "\n")
    texto = RE_FRONTMATTER.sub("", texto)
    texto = RE_COMENTARIO_HTML.sub("", texto)
    texto = RE_IMG.sub(r"[imagen: \1]", texto)
    texto = RE_ENLACE.sub(r"\1 (\2)", texto)
    # Tablas markdown -> filas con separador
    lineas_salida: list[str] = []
    for linea in texto.split("\n"):
        nucleo = linea.strip()
        if nucleo.startswith("|") and nucleo.endswith("|"):
            celdas = [c.strip() for c in nucleo.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in celdas):  # separador |---|---|
                continue
            lineas_salida.append("  ·  ".join(c for c in celdas if c != ""))
            continue
        lineas_salida.append(linea)
    texto = "\n".join(lineas_salida)
    texto = RE_NEGRITA.sub(r"\2", texto)
    texto = RE_CURSIVA.sub(r"\2", texto)
    texto = RE_CODIGO.sub(r"\1", texto)
    texto = RE_ENCABEZADO.sub("", texto)
    texto = RE_CITA.sub("", texto)
    texto = RE_LISTA.sub(r"\1- ", texto)
    # quitar líneas de cerca de código (``` / ~~~)
    texto = "\n".join(l for l in texto.split("\n") if not l.strip().startswith(("```", "~~~")))
    texto = RE_HR.sub("", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip() + "\n"


def convertir(ruta: Path) -> Path | None:
    if ruta.suffix.lower() != ".md":
        return None
    destino = ruta.with_suffix(".txt")
    destino.write_text(md_a_txt(ruta.read_text(encoding="utf-8")), encoding="utf-8")
    return destino


def main(argv: list[str]) -> int:
    objetivos = argv or ["."]
    generados: list[Path] = []
    for objetivo in objetivos:
        ruta = Path(objetivo)
        if ruta.is_dir():
            candidatos = sorted(ruta.rglob("*.md"))
        elif ruta.suffix.lower() == ".md":
            candidatos = [ruta]
        else:
            candidatos = []
        for candidato in candidatos:
            resultado = convertir(candidato)
            if resultado:
                generados.append(resultado)
                print(f"{candidato} -> {resultado}")
    print(f"\n{len(generados)} archivos .txt generados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
