"""Tokens de sesión firmados (stateless).

No dependen de memoria del servidor: siguen siendo válidos tras reiniciar la
app, y no se puede falsificar el usuario sin la clave secreta.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

from ..configuracion import SECRETO_SESION, TOKEN_DURACION_HORAS


def crear_token(usuario_id: int) -> str:
    payload = json.dumps(
        {"usuario_id": usuario_id, "exp": time.time() + TOKEN_DURACION_HORAS * 3600},
        separators=(",", ":"),
    ).encode("utf-8")
    codificado = base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")
    firma = hmac.new(SECRETO_SESION.encode(), codificado.encode(), hashlib.sha256).hexdigest()
    return f"{codificado}.{firma}"


def verificar_token(token: str | None) -> int | None:
    """Devuelve el id de usuario o None si el token es inválido/expirado."""
    if not token or "." not in token:
        return None
    codificado, firma = token.rsplit(".", 1)
    esperada = hmac.new(SECRETO_SESION.encode(), codificado.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(firma, esperada):
        return None
    try:
        relleno = "=" * (-len(codificado) % 4)
        datos = json.loads(base64.urlsafe_b64decode(codificado + relleno))
        if float(datos["exp"]) < time.time():
            return None
        return int(datos["usuario_id"])
    except (ValueError, KeyError, TypeError):
        return None
