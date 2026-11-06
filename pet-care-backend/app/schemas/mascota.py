from datetime import date
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


def _validar_y_formatear_nombre(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > 50:
        raise ValueError("no puede superar los 50 caracteres")
    return valor.title()


def _validar_y_formatear_especie(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > 30:
        raise ValueError("no puede superar los 30 caracteres")
    return valor.capitalize()


def _validar_y_formatear_raza(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > 50:
        raise ValueError("no puede superar los 50 caracteres")
    return valor.title()


def _validar_y_formatear_sexo(valor: str) -> str:
    valor = valor.strip().lower()
    if valor not in ("macho", "hembra"):
        raise ValueError("el sexo solo puede ser 'macho' o 'hembra'")
    return valor


def _validar_y_formatear_color(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > 30:
        raise ValueError("no puede superar los 30 caracteres")
    return valor.capitalize()


def _validar_peso(valor: Decimal) -> Decimal:
    if valor <= 0:
        raise ValueError("debe ser un número mayor a 0")
    return valor


def _validar_numero_chip(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede ser una cadena vacía o solo espacios; omite el campo en su lugar")
    if len(valor) != 15:
        raise ValueError("el número de chip debe tener exactamente 15 caracteres")
    return valor


def _validar_texto_opcional(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede ser una cadena vacía o solo espacios; omite el campo en su lugar")
    return valor


def _validar_fecha_nacimiento(valor: date) -> date:
    if valor > date.today():
        raise ValueError("no puede estar en el futuro")
    return valor


class MascotaBase(BaseModel):
    """Campos compartidos entre creación y lectura."""

    nombre: str
    especie: str
    raza: str
    sexo: str
    fecha_nacimiento: date
    peso_kg: Decimal
    color_mascota: str
    numero_chip: Optional[str] = None
    foto_url: Optional[str] = None
    alergias: Optional[str] = None
    condiciones_medicas: Optional[str] = None

    @field_validator("nombre")
    @classmethod
    def validar_nombre(cls, valor: str) -> str:
        return _validar_y_formatear_nombre(valor)

    @field_validator("especie")
    @classmethod
    def validar_especie(cls, valor: str) -> str:
        return _validar_y_formatear_especie(valor)

    @field_validator("raza")
    @classmethod
    def validar_raza(cls, valor: str) -> str:
        return _validar_y_formatear_raza(valor)

    @field_validator("sexo")
    @classmethod
    def validar_sexo(cls, valor: str) -> str:
        return _validar_y_formatear_sexo(valor)

    @field_validator("color_mascota")
    @classmethod
    def validar_color(cls, valor: str) -> str:
        return _validar_y_formatear_color(valor)

    @field_validator("peso_kg")
    @classmethod
    def validar_peso_positivo(cls, valor: Decimal) -> Decimal:
        return _validar_peso(valor)

    @field_validator("numero_chip")
    @classmethod
    def validar_chip(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_numero_chip(valor)

    @field_validator("foto_url", "alergias", "condiciones_medicas")
    @classmethod
    def campos_opcionales_no_vacios(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor)


class MascotaCreate(MascotaBase):
    """Lo que recibe el backend al crear una mascota."""

    @field_validator("fecha_nacimiento")
    @classmethod
    def validar_fecha_nacimiento(cls, valor: date) -> date:
        return _validar_fecha_nacimiento(valor)


class MascotaUpdate(BaseModel):
    """Campos que un usuario puede actualizar en su mascota."""

    nombre: Optional[str] = None
    especie: Optional[str] = None
    raza: Optional[str] = None
    sexo: Optional[str] = None
    fecha_nacimiento: Optional[date] = None
    peso_kg: Optional[Decimal] = None
    color_mascota: Optional[str] = None
    numero_chip: Optional[str] = None
    foto_url: Optional[str] = None
    alergias: Optional[str] = None
    condiciones_medicas: Optional[str] = None

    @field_validator("nombre")
    @classmethod
    def validar_nombre(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_y_formatear_nombre(valor) if valor is not None else valor

    @field_validator("especie")
    @classmethod
    def validar_especie(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_y_formatear_especie(valor) if valor is not None else valor

    @field_validator("raza")
    @classmethod
    def validar_raza(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_y_formatear_raza(valor) if valor is not None else valor

    @field_validator("sexo")
    @classmethod
    def validar_sexo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_y_formatear_sexo(valor) if valor is not None else valor

    @field_validator("color_mascota")
    @classmethod
    def validar_color(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_y_formatear_color(valor) if valor is not None else valor

    @field_validator("peso_kg")
    @classmethod
    def validar_peso_positivo(cls, valor: Optional[Decimal]) -> Optional[Decimal]:
        return _validar_peso(valor) if valor is not None else valor

    @field_validator("numero_chip")
    @classmethod
    def validar_chip(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_numero_chip(valor)

    @field_validator("foto_url", "alergias", "condiciones_medicas")
    @classmethod
    def campos_opcionales_no_vacios(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor)

    @field_validator("fecha_nacimiento")
    @classmethod
    def validar_fecha_nacimiento(cls, valor: Optional[date]) -> Optional[date]:
        return _validar_fecha_nacimiento(valor) if valor is not None else valor


class MascotaResponse(MascotaBase):
    """Lo que se devuelve al cliente."""

    model_config = ConfigDict(from_attributes=True)

    id_mascota: int
    id_usuario: int
    activo: bool
