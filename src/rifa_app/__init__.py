"""Rifa App — aplicación POO de 4 capas (FRONTEND · API · BACK · ORM).

La capa BACK contiene reglas de negocio puras; la ORM solo persistencia; la
API expone contratos y un servidor HTTP JSON; el FRONTEND consume exclusivamente
la API (CLI y aplicación web).
"""

from __future__ import annotations

__version__ = "2.1.0"
__all__ = ["__version__"]
