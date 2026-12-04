from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, ConfigDict, field_validator

from app.schemas.validadores import (
    validar_contrasena_inicial,
    validar_telefono_opcional,
)


def _validar_nombre_usuario(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > 100:
        raise ValueError("no puede superar los 100 caracteres")
    return valor


class UsuarioBase(BaseModel):
    """Campos comunes compartidos entre creación y lectura."""

    nombre_completo: str
    correo_electronico: EmailStr
    telefono: Optional[str] = None
    direccion: Optional[str] = None

    @field_validator("nombre_completo")
    @classmethod
    def validar_nombre_completo(cls, valor: str) -> str:
        return _validar_nombre_usuario(valor)

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, valor: Optional[str]) -> Optional[str]:
        return validar_telefono_opcional(valor)


class UsuarioCreate(UsuarioBase):
    """Lo que se recibe al registrar un usuario (incluye password en texto plano, solo de entrada)."""

    contrasena: str

    @field_validator("contrasena")
    @classmethod
    def validar_contrasena(cls, valor: str) -> str:
        return validar_contrasena_inicial(valor)


class UsuarioUpdate(BaseModel):
    """Campos que un usuario puede actualizar de su propio perfil. Todos opcionales."""

    nombre_completo: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None

    @field_validator("nombre_completo")
    @classmethod
    def validar_nombre_completo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_nombre_usuario(valor) if valor is not None else valor

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, valor: Optional[str]) -> Optional[str]:
        return validar_telefono_opcional(valor)

class UsuarioResponse(UsuarioBase):
    """Lo que se devuelve al cliente. NUNCA incluye contrasena_hash."""

    model_config = ConfigDict(from_attributes=True)

    id_usuario: int
    rol: str
    activo: bool
    fecha_registro: datetime


ROLES_VALIDOS = ("cliente", "administrador", "profesional", "gestor")
# El rol 'profesional' solo se asigna al crear la cuenta de un profesional.
# Nunca por cambio manual de rol. Lo mismo para 'gestor': solo se asigna
# al crear la cuenta de un gestor de veterinaria.
ROLES_ASIGNABLES = ("cliente", "administrador")


class UsuarioRolUpdate(BaseModel):
    """Lo que se recibe al cambiar el rol de un usuario (solo administrador)."""

    rol: str

    @field_validator("rol")
    @classmethod
    def validar_rol(cls, valor: str) -> str:
        if valor not in ROLES_ASIGNABLES:
            raise ValueError(
                f"Rol inválido. Los roles asignables son: {', '.join(ROLES_ASIGNABLES)}"
            )
        return valor


class UsuarioActivoUpdate(BaseModel):
    """Lo que el admin envia para activar o desactivar la cuenta de otro.

    Desactivar es el soft delete de la cuenta: el usuario deja de poder
    iniciar sesion sin perder su historial.
    """

    activo: bool


class UsuarioLogin(BaseModel):
    """Lo que se recibe al hacer login."""

    correo_electronico: EmailStr
    contrasena: str


class Token(BaseModel):
    """Lo que se devuelve tras un login exitoso."""

    access_token: str
    token_type: str = "bearer"