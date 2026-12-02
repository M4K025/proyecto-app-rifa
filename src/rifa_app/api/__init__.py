"""Capa API: contratos DTO, fachada y servidor HTTP JSON."""

from .controladores import Api
from .contratos import (
    ENDPOINTS,
    ApartarRequest,
    ComprarRequest,
    CrearRifaRequest,
    LoginRequest,
    RegistrarRequest,
)
from .servidor import ServidorRifa, crear_servidor, servir

__all__ = [
    "Api", "ENDPOINTS", "CrearRifaRequest", "ApartarRequest", "ComprarRequest",
    "RegistrarRequest", "LoginRequest", "ServidorRifa", "crear_servidor", "servir",
]
