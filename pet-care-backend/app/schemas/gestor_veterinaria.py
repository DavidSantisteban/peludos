from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator

from app.schemas.validadores import (
    validar_contrasena_inicial,
    validar_email_opcional,
    validar_telefono_opcional,
    validar_y_formatear_nombre_completo,
)


class GestorVeterinariaBase(BaseModel):
    """Campos compartidos entre creacion y lectura."""

    id_veterinaria: int
    nombre_completo: str
    telefono: Optional[str] = None
    correo_electronico: Optional[str] = None

    @field_validator("nombre_completo")
    @classmethod
    def validar_nombre_completo(cls, valor: str) -> str:
        return validar_y_formatear_nombre_completo(valor)

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, valor: Optional[str]) -> Optional[str]:
        return validar_telefono_opcional(valor)

    @field_validator("correo_electronico")
    @classmethod
    def validar_correo(cls, valor: Optional[str]) -> Optional[str]:
        return validar_email_opcional(valor)


class GestorVeterinariaCreate(GestorVeterinariaBase):
    """Lo que recibe el backend al crear la ficha de un gestor."""

    pass


class GestorVeterinariaUpdate(BaseModel):
    """Campos que se pueden actualizar en un gestor."""

    id_veterinaria: Optional[int] = None
    nombre_completo: Optional[str] = None
    telefono: Optional[str] = None
    correo_electronico: Optional[str] = None

    @field_validator("nombre_completo")
    @classmethod
    def validar_nombre_completo(cls, valor: Optional[str]) -> Optional[str]:
        return validar_y_formatear_nombre_completo(valor) if valor is not None else valor

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, valor: Optional[str]) -> Optional[str]:
        return validar_telefono_opcional(valor)

    @field_validator("correo_electronico")
    @classmethod
    def validar_correo(cls, valor: Optional[str]) -> Optional[str]:
        return validar_email_opcional(valor)


class GestorVeterinariaResponse(GestorVeterinariaBase):
    """Lo que se devuelve al cliente."""

    model_config = ConfigDict(from_attributes=True)

    id_gestor: int
    id_usuario: Optional[int] = None
    activo: bool


class CuentaGestorCreate(BaseModel):
    """Lo que el admin envia para crear la cuenta de un gestor.

    No hay envio de correo: la contrasena inicial se comparte por otro
    canal y el gestor debe cambiarla en su primer login (fuera de alcance).
    """

    correo_electronico: EmailStr
    contrasena: str

    @field_validator("contrasena")
    @classmethod
    def validar_contrasena(cls, valor: str) -> str:
        return validar_contrasena_inicial(valor)
