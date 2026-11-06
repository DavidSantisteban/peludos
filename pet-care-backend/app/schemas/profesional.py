from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator


def _validar_y_formatear_nombre_completo(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > 100:
        raise ValueError("no puede superar los 100 caracteres")
    return valor.title()


def _validar_y_formatear_especialidad(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > 50:
        raise ValueError("no puede superar los 50 caracteres")
    return valor.title()


def _validar_numero_registro_profesional(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > 30:
        raise ValueError("no puede superar los 30 caracteres")
    return valor


def _validar_telefono_opcional(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede ser una cadena vacía o solo espacios; omite el campo en su lugar")
    if len(valor) > 20:
        raise ValueError("no puede superar los 20 caracteres")
    return valor


def _validar_email_opcional(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede ser una cadena vacía o solo espacios; omite el campo en su lugar")
    if len(valor) > 100:
        raise ValueError("no puede superar los 100 caracteres")
    return valor.lower()


class ProfesionalBase(BaseModel):
    """Campos compartidos entre creación y lectura."""

    id_veterinaria: int
    nombre_completo: str
    especialidad: str
    numero_registro_profesional: str
    telefono: Optional[str] = None
    correo_electronico: Optional[str] = None

    @field_validator("nombre_completo")
    @classmethod
    def validar_nombre_completo(cls, valor: str) -> str:
        return _validar_y_formatear_nombre_completo(valor)

    @field_validator("especialidad")
    @classmethod
    def validar_especialidad(cls, valor: str) -> str:
        return _validar_y_formatear_especialidad(valor)

    @field_validator("numero_registro_profesional")
    @classmethod
    def validar_numero_registro(cls, valor: str) -> str:
        return _validar_numero_registro_profesional(valor)

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_telefono_opcional(valor)

    @field_validator("correo_electronico")
    @classmethod
    def validar_correo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_email_opcional(valor)


class ProfesionalCreate(ProfesionalBase):
    """Lo que recibe el backend al crear un profesional."""

    pass


class ProfesionalUpdate(BaseModel):
    """Campos que se pueden actualizar en un profesional."""

    id_veterinaria: Optional[int] = None
    nombre_completo: Optional[str] = None
    especialidad: Optional[str] = None
    numero_registro_profesional: Optional[str] = None
    telefono: Optional[str] = None
    correo_electronico: Optional[str] = None

    @field_validator("nombre_completo")
    @classmethod
    def validar_nombre_completo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_y_formatear_nombre_completo(valor) if valor is not None else valor

    @field_validator("especialidad")
    @classmethod
    def validar_especialidad(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_y_formatear_especialidad(valor) if valor is not None else valor

    @field_validator("numero_registro_profesional")
    @classmethod
    def validar_numero_registro(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_numero_registro_profesional(valor) if valor is not None else valor

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_telefono_opcional(valor)

    @field_validator("correo_electronico")
    @classmethod
    def validar_correo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_email_opcional(valor)


class ProfesionalResponse(ProfesionalBase):
    """Lo que se devuelve al cliente."""

    model_config = ConfigDict(from_attributes=True)

    id_profesional: int
    id_usuario: Optional[int] = None
    activo: bool


class CuentaProfesionalCreate(BaseModel):
    """Lo que el admin envia para crear la cuenta de un profesional.

    No hay envio de correo: la contrasena inicial se comparte por otro canal
    y el profesional debe cambiarla en su primer login (fuera de alcance).
    """

    correo_electronico: EmailStr
    contrasena: str

    @field_validator("contrasena")
    @classmethod
    def validar_contrasena(cls, valor: str) -> str:
        if len(valor) < 8:
            raise ValueError("debe tener al menos 8 caracteres")
        if len(valor) > 72:
            raise ValueError("no puede superar los 72 caracteres (limite de bcrypt)")
        return valor
