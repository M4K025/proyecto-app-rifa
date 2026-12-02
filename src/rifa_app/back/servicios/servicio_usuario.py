"""Servicio Usuario: alta, autenticación y consulta."""

from __future__ import annotations

from ...errores import ErrorValidacion, NoAutorizado, NoEncontrado
from ..dominio import RolUsuario, Usuario


class ServicioUsuario:
    def __init__(self, repo):
        self.repo = repo

    def registrar(
        self,
        nombre: str,
        correo: str,
        contrasena: str | None = None,
        **extra: object,
    ) -> Usuario:
        correo = str(correo).strip().lower()
        if self.repo.buscar_por(correo=correo):
            raise ErrorValidacion("el correo ya está registrado")
        rol = extra.pop("rol", RolUsuario.CLIENTE)
        if isinstance(rol, str):
            try:
                rol = RolUsuario(rol)
            except ValueError as exc:
                raise ErrorValidacion(f"rol inválido: {rol}") from exc
        usuario = Usuario(
            id=0,
            nombre=nombre,
            correo=correo,
            telefono=str(extra.pop("telefono", "") or ""),
            documento=str(extra.pop("documento", "") or ""),
            rol=rol,
        )
        usuario.registrar(contrasena)
        with self.repo.transaccion():
            return self.repo.guardar(usuario)

    def autenticar(self, correo: str, contrasena: str) -> Usuario:
        usuarios = self.repo.buscar_por(correo=str(correo).strip().lower())
        usuario = usuarios[0] if usuarios else None
        if usuario is None or not usuario.iniciar_sesion(contrasena):
            raise NoAutorizado("correo o contraseña incorrectos")
        return usuario

    def obtener(self, usuario_id: int) -> Usuario:
        usuario = self.repo.obtener(usuario_id)
        if usuario is None:
            raise NoEncontrado(f"usuario {usuario_id} no existe")
        return usuario

    def buscar_por_correo(self, correo: str) -> Usuario | None:
        usuarios = self.repo.buscar_por(correo=str(correo).strip().lower())
        return usuarios[0] if usuarios else None

    def listar(self) -> list[Usuario]:
        return self.repo.listar()
