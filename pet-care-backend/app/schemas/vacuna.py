from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _validar_texto_obligatorio(valor: str, longitud_maxima: int) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > longitud_maxima:
        raise ValueError(f"no puede superar los {longitud_maxima} caracteres")
    return valor


def _validar_texto_opcional(
    valor: Optional[str], longitud_maxima: int
) -> Optional[str]:
    if valor is None:
        return valor
    return _validar_texto_obligatorio(valor, longitud_maxima)


def _validar_rango_fechas(
    fecha_aplicacion: Optional[date], fecha_proxima_dosis: Optional[date]
) -> None:
    if (
        fecha_aplicacion is not None
        and fecha_proxima_dosis is not None
        and fecha_proxima_dosis < fecha_aplicacion
    ):
        raise ValueError(
            "la fecha_proxima_dosis no puede ser anterior a la fecha_aplicacion"
        )


class VacunaBase(BaseModel):
    """Campos compartidos entre creación y lectura."""

    id_mascota: int
    id_recordatorio: Optional[int] = None
    nombre_vacuna: str
    fecha_aplicacion: date
    fecha_proxima_dosis: Optional[date] = None
    numero_dosis: int = Field(default=1, ge=1)
    lote: Optional[str] = None
    veterinario_nombre: Optional[str] = None

    @field_validator("nombre_vacuna")
    @classmethod
    def validar_nombre_vacuna(cls, valor: str) -> str:
        return _validar_texto_obligatorio(valor, 100)

    @field_validator("lote")
    @classmethod
    def validar_lote(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor, 50)

    @field_validator("veterinario_nombre")
    @classmethod
    def validar_veterinario_nombre(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor, 100)

    @model_validator(mode="after")
    def validar_rango_fechas(self):
        _validar_rango_fechas(self.fecha_aplicacion, self.fecha_proxima_dosis)
        return self


class VacunaCreate(VacunaBase):
    """Lo que recibe el backend al crear una vacuna."""


class VacunaUpdate(BaseModel):
    """Campos que se pueden actualizar en una vacuna."""

    id_mascota: Optional[int] = None
    id_recordatorio: Optional[int] = None
    nombre_vacuna: Optional[str] = None
    fecha_aplicacion: Optional[date] = None
    fecha_proxima_dosis: Optional[date] = None
    numero_dosis: Optional[int] = Field(default=None, ge=1)
    lote: Optional[str] = None
    veterinario_nombre: Optional[str] = None

    @field_validator("nombre_vacuna")
    @classmethod
    def validar_nombre_vacuna(cls, valor: Optional[str]) -> Optional[str]:
        return (
            _validar_texto_obligatorio(valor, 100) if valor is not None else valor
        )

    @field_validator("lote")
    @classmethod
    def validar_lote(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor, 50)

    @field_validator("veterinario_nombre")
    @classmethod
    def validar_veterinario_nombre(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor, 100)

    @model_validator(mode="after")
    def validar_rango_fechas(self):
        _validar_rango_fechas(self.fecha_aplicacion, self.fecha_proxima_dosis)
        return self


class VacunaResponse(VacunaBase):
    """Lo que se devuelve al cliente."""

    model_config = ConfigDict(from_attributes=True)

    id_vacuna: int
    fecha_creacion: datetime
