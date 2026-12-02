"""Entidad Usuario: identidad, credenciales y rol.

El hash de la contraseña se calcula con PBKDF2-HMAC-SHA256 (stdlib). El objeto
no conoce la base de datos: solo valida y transforma su propio estado.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass

from ...errores import ErrorValidacion
from .enums import RolUsuario

_CORREO_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_ITERACIONES = 120_000


def hash_contrasena(contrasena: str, sal: str | None = None) -> str:
    """Devuelve ``sal$hash`` listo para persistir."""
    sal = sal or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", contrasena.encode("utf-8"), bytes.fromhex(sal), _ITERACIONES
    )
    return f"{sal}${digest.hex()}"


@dataclass
class Usuario:
    id: int
    nombre: str
    correo: str
    telefono: str = ""
    documento: str = ""
    rol: RolUsuario = RolUsuario.CLIENTE
    contrasena_hash: str = ""
    activo: bool = True

    def registrar(self, contrasena: str | None = None) -> None:
        """Valida los datos y, si se da contraseña, la almacena hasheada."""
        if not self.nombre.strip():
            raise ErrorValidacion("el nombre es obligatorio")
        if not _CORREO_RE.fullmatch(self.correo.strip()):
            raise ErrorValidacion("correo inválido")
        self.correo = self.correo.strip().lower()
        if contrasena is not None:
            self.establecer_contrasena(contrasena)

    def establecer_contrasena(self, contrasena: str) -> None:
        if len(contrasena) < 6:
            raise ErrorValidacion("la contraseña debe tener al menos 6 caracteres")
        self.contrasena_hash = hash_contrasena(contrasena)

    def verificar_contrasena(self, contrasena: str) -> bool:
        if not self.contrasena_hash or "$" not in self.contrasena_hash:
            return False
        sal, esperado = self.contrasena_hash.split("$", 1)
        try:
            digest = hashlib.pbkdf2_hmac(
                "sha256", contrasena.encode("utf-8"), bytes.fromhex(sal), _ITERACIONES
            )
        except ValueError:
            return False
        return hmac.compare_digest(digest.hex(), esperado)

    def iniciar_sesion(self, contrasena: str) -> bool:
        return self.activo and self.verificar_contrasena(contrasena)

    def actualizar(self, **cambios: object) -> None:
        """Actualiza solo campos conocidos y valida el rol."""
        permitidos = {
            "nombre", "correo", "telefono", "documento", "rol", "activo"
        }
        desconocidos = set(cambios) - permitidos
        if desconocidos:
            raise ErrorValidacion(f"campos no actualizables: {sorted(desconocidos)}")
        for clave, valor in cambios.items():
            if clave == "rol":
                valor = RolUsuario(valor)
            setattr(self, clave, valor)
        self.registrar()
