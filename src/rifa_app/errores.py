"""Errores de la aplicación.

Se definen en un único módulo para que la capa de transporte (API HTTP) pueda
traducirlos a códigos de estado sin importar servicios concretos. Heredan de
excepciones builtin para mantener compatibilidad con el código existente.
"""

from __future__ import annotations


class ErrorRifa(Exception):
    """Error base del dominio de la rifa."""


class ErrorValidacion(ErrorRifa, ValueError):
    """Datos de entrada inválidos (400 Bad Request)."""


class NoEncontrado(ErrorRifa, LookupError):
    """Recurso inexistente (404 Not Found)."""


class Conflicto(ErrorRifa):
    """El recurso existe o su estado no permite la operación (409)."""


class NoAutorizado(ErrorRifa, PermissionError):
    """Credenciales ausentes/incorrectas (401) o rol insuficiente (403)."""

    def __init__(self, mensaje: str, codigo: int = 401) -> None:
        super().__init__(mensaje)
        self.codigo = codigo
