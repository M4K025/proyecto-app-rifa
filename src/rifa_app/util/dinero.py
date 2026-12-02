"""Aritmética y presentación de dinero con `Decimal`.

COP no tiene centavos, pero usamos `Decimal` para que los totales y la
reconciliación sean exactos y no dependan de punto flotante binario.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Iterable

CERO = Decimal("0")


def a_decimal(valor: object) -> Decimal:
    """Convierte a Decimal sin perder precisión."""
    if valor is None:
        return CERO
    if isinstance(valor, Decimal):
        return valor
    if isinstance(valor, int):
        return Decimal(valor)
    if isinstance(valor, float):
        return Decimal(str(valor))
    return Decimal(str(valor))


def redondear_dinero(valor: object, decimales: int = 0) -> Decimal:
    """Redondea por defecto a peso entero (COP no usa centavos)."""
    paso = Decimal(1).scaleb(-decimales)
    return a_decimal(valor).quantize(paso, rounding=ROUND_HALF_UP)


def total(valores: Iterable[object], decimales: int = 0) -> Decimal:
    suma = CERO
    for v in valores:
        suma += a_decimal(v)
    return redondear_dinero(suma, decimales)


def formato_cop(valor: object) -> str:
    """Formato $1.234.567 (miles con punto, sin centavos)."""
    n = redondear_dinero(valor, 0)
    signo = "-" if n < 0 else ""
    entero = int(abs(n))
    partes = []
    s = str(entero)
    while len(s) > 3:
        partes.append(s[-3:])
        s = s[:-3]
    partes.append(s)
    return f"${signo}{'.'.join(reversed(partes))}"
