from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


def _validar_y_formatear_nombre_comercial(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > 100:
        raise ValueError("no puede superar los 100 caracteres")
    return valor.title()


def _validar_direccion(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    return valor


def _validar_telefono(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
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


def _validar_texto_opcional(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede ser una cadena vacía o solo espacios; omite el campo en su lugar")
    return valor


def _validar_latitud(valor: Optional[Decimal]) -> Optional[Decimal]:
    if valor is None:
        return valor
    if valor < Decimal("-90") or valor > Decimal("90"):
        raise ValueError("la latitud debe estar entre -90 y 90")
    return valor


def _validar_longitud(valor: Optional[Decimal]) -> Optional[Decimal]:
    if valor is None:
        return valor
    if valor < Decimal("-180") or valor > Decimal("180"):
        raise ValueError("la longitud debe estar entre -180 y 180")
    return valor


def _validar_calificacion(valor: Decimal) -> Decimal:
    if valor < Decimal("0") or valor > Decimal("5"):
        raise ValueError("la calificación debe estar entre 0 y 5")
    return valor


class VeterinariaBase(BaseModel):
    """Campos compartidos entre creación y lectura."""

    nombre_comercial: str
    direccion: str
    telefono: str
    correo_electronico: Optional[str] = None
    horario_atencion: Optional[str] = None
    latitud: Optional[Decimal] = None
    longitud: Optional[Decimal] = None
    calificacion_promedio: Decimal = Decimal("0.00")

    @field_validator("nombre_comercial")
    @classmethod
    def validar_nombre_comercial(cls, valor: str) -> str:
        return _validar_y_formatear_nombre_comercial(valor)

    @field_validator("direccion")
    @classmethod
    def validar_direccion(cls, valor: str) -> str:
        return _validar_direccion(valor)

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, valor: str) -> str:
        return _validar_telefono(valor)

    @field_validator("correo_electronico")
    @classmethod
    def validar_correo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_email_opcional(valor)

    @field_validator("horario_atencion")
    @classmethod
    def validar_horario(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor)

    @field_validator("latitud")
    @classmethod
    def validar_latitud(cls, valor: Optional[Decimal]) -> Optional[Decimal]:
        return _validar_latitud(valor)

    @field_validator("longitud")
    @classmethod
    def validar_longitud(cls, valor: Optional[Decimal]) -> Optional[Decimal]:
        return _validar_longitud(valor)

    @field_validator("calificacion_promedio")
    @classmethod
    def validar_calificacion(cls, valor: Decimal) -> Decimal:
        return _validar_calificacion(valor)


class VeterinariaCreate(VeterinariaBase):
    """Lo que recibe el backend al crear una veterinaria."""

    pass


class VeterinariaUpdate(BaseModel):
    """Campos que un usuario puede actualizar en la veterinaria."""

    nombre_comercial: Optional[str] = None
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    correo_electronico: Optional[str] = None
    horario_atencion: Optional[str] = None
    latitud: Optional[Decimal] = None
    longitud: Optional[Decimal] = None
    calificacion_promedio: Optional[Decimal] = None

    @field_validator("nombre_comercial")
    @classmethod
    def validar_nombre_comercial(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_y_formatear_nombre_comercial(valor) if valor is not None else valor

    @field_validator("direccion")
    @classmethod
    def validar_direccion(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_direccion(valor) if valor is not None else valor

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_telefono(valor) if valor is not None else valor

    @field_validator("correo_electronico")
    @classmethod
    def validar_correo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_email_opcional(valor)

    @field_validator("horario_atencion")
    @classmethod
    def validar_horario(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor)

    @field_validator("latitud")
    @classmethod
    def validar_latitud(cls, valor: Optional[Decimal]) -> Optional[Decimal]:
        return _validar_latitud(valor)

    @field_validator("longitud")
    @classmethod
    def validar_longitud(cls, valor: Optional[Decimal]) -> Optional[Decimal]:
        return _validar_longitud(valor)

    @field_validator("calificacion_promedio")
    @classmethod
    def validar_calificacion(cls, valor: Optional[Decimal]) -> Optional[Decimal]:
        return _validar_calificacion(valor) if valor is not None else valor


class VeterinariaResponse(VeterinariaBase):
    """Lo que se devuelve al cliente."""

    model_config = ConfigDict(from_attributes=True)

    id_veterinaria: int
    activo: bool
