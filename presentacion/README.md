# Presentación — Rifa App

Todo para preparar la exposición del proyecto. Separado por secciones para repartir entre **cualquier** número de personas.

## Archivos

| Archivo | Qué es |
|---|---|
| **`ALCANCES_Y_LIMITACIONES.md`** | Revisión honesta de qué cubre, qué no, por capa, limitaciones y roadmap. |
| **`DIAPOSITIVAS.md`** | Slides en **Marp-compatible Markdown** (`---` por diapositiva; separadores de sección `<!-- SECCIÓN ... -->`). |
| **`DIAPOSITIVAS.html`** | **Presentación offline**, sin dependencias. Abrir en navegador. |
| **`GUION.md`** | **Guion hablado** por sección: qué decir, qué mostrar, tiempo, preguntas, reparto libre, Q&A. |

## Ver las diapositivas

```powershell
# Opción 1 — offline, sin instalar nada
start .\presentacion\DIAPOSITIVAS.html        # o doble clic

# Opción 2 — PowerPoint nativo (editable, 16:9, 36 diapositivas)
start .\presentacion\DIAPOSITIVAS.pptx

# Opción 3 — con Marp (si lo tienes)
marp presentacion/DIAPOSITIVAS.md --preview
```

## Versiones generadas

| Artefacto | Cómo se genera |
|---|---|
| `DIAPOSITIVAS.pptx` | `python -m pip install python-pptx` · `python scripts/generar_pptx.py` |
| `*.txt` (esta carpeta, `../docs`, `../README.txt`) | `python scripts/md_a_txt.py presentacion docs README.md` |

`.md` es la fuente; `.txt`, `.html`, `.pptx` son derivados. `DIAPOSITIVAS.pptx` abre en PowerPoint **sin** necesitar `python-pptx`; la librería solo se requiere para *regenerarlo*.

**Controles (`DIAPOSITIVAS.html`):** `→`/`Espacio`/`PageDown` siguiente · `←`/`PageUp` anterior · `Home`/`End` · **swipe** móvil · `#N` en la URL salta a la diapositiva · 🖨️ imprimir/Guardar como PDF · `p`... (usar botón 🖨️).

## Reparto por secciones

Secciones independientes (ver tabla en `GUION.md`): **A Visión · B Arquitectura · C Dominio · D Flujo de compra · E Dinero+recibo · F Interfaces · G Persistencia · H Seguridad · I Calidad · J Demo · K Alcances/Limitaciones**. No se sabe cuántos son: **una persona = varias secciones** o **varias por sección**. Sugerencias para 1/2/3/4+ personas en `GUION.md`.

## Demo para la sección J

```powershell
python rifa.py                              # web :8000
python -B -m unittest discover -s tests -q  # 36 OK
```
Cuentas demo: `organizador@rifa.test` / `cliente@rifa.test`, clave `rifa2026`. Flujo sugerido en `GUION.md`.
