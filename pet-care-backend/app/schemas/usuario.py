from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, ConfigDict, field_validator


class UsuarioBase(BaseModel):
    """Campos comunes compartidos entre creación y lectura."""

    nombre_completo: str
    correo_electronico: EmailStr
    telefono: Optional[str] = None
    direccion: Optional[str] = None


class UsuarioCreate(UsuarioBase):
    """Lo que se recibe al registrar un usuario (incluye password en texto plano, solo de entrada)."""

    contrasena: str


class UsuarioUpdate(BaseModel):
    """Campos que un usuario puede actualizar de su propio perfil. Todos opcionales."""

    nombre_completo: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None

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