from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


def _validar_texto_obligatorio(valor: str, longitud_maxima: int) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > longitud_maxima:
        raise ValueError(f"no puede superar los {longitud_maxima} caracteres")
    return valor


def _validar_texto_opcional(
    valor: Optional[str], longitud_maxima: Optional[int] = None
) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError(
            "no puede ser una cadena vacía o solo espacios; omite el campo en su lugar"
        )
    if longitud_maxima is not None and len(valor) > longitud_maxima:
        raise ValueError(f"no puede superar los {longitud_maxima} caracteres")
    return valor


def _validar_rango_fechas(
    fecha_inicio: Optional[date], fecha_fin: Optional[date]
) -> None:
    if fecha_inicio is not None and fecha_fin is not None and fecha_fin < fecha_inicio:
        raise ValueError("la fecha_fin no puede ser anterior a la fecha_inicio")


class MedicamentoBase(BaseModel):
    """Campos compartidos entre creación y lectura."""

    id_mascota: int
    id_recordatorio: Optional[int] = None
    nombre_medicamento: str
    dosis: Optional[str] = None
    unidad_medida: Optional[str] = None
    frecuencia_administracion: Optional[str] = None
    fecha_inicio: date
    fecha_fin: Optional[date] = None
    observaciones: Optional[str] = None

    @field_validator("nombre_medicamento")
    @classmethod
    def validar_nombre_medicamento(cls, valor: str) -> str:
        return _validar_texto_obligatorio(valor, 100)

    @field_validator("dosis")
    @classmethod
    def validar_dosis(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor, 50)

    @field_validator("unidad_medida")
    @classmethod
    def validar_unidad_medida(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor, 20)

    @field_validator("frecuencia_administracion")
    @classmethod
    def validar_frecuencia_administracion(
        cls, valor: Optional[str]
    ) -> Optional[str]:
        return _validar_texto_opcional(valor, 50)

    @field_validator("observaciones")
    @classmethod
    def validar_observaciones(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor)

    @model_validator(mode="after")
    def validar_rango_fechas(self):
        _validar_rango_fechas(self.fecha_inicio, self.fecha_fin)
        return self


class MedicamentoCreate(MedicamentoBase):
    """Lo que recibe el backend al crear un medicamento."""


class MedicamentoUpdate(BaseModel):
    """Campos que se pueden actualizar en un medicamento."""

    id_mascota: Optional[int] = None
    id_recordatorio: Optional[int] = None
    nombre_medicamento: Optional[str] = None
    dosis: Optional[str] = None
    unidad_medida: Optional[str] = None
    frecuencia_administracion: Optional[str] = None
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    observaciones: Optional[str] = None

    @field_validator("nombre_medicamento")
    @classmethod
    def validar_nombre_medicamento(cls, valor: Optional[str]) -> Optional[str]:
        return (
            _validar_texto_obligatorio(valor, 100) if valor is not None else valor
        )

    @field_validator("dosis")
    @classmethod
    def validar_dosis(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor, 50)

    @field_validator("unidad_medida")
    @classmethod
    def validar_unidad_medida(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor, 20)

    @field_validator("frecuencia_administracion")
    @classmethod
    def validar_frecuencia_administracion(
        cls, valor: Optional[str]
    ) -> Optional[str]:
        return _validar_texto_opcional(valor, 50)

    @field_validator("observaciones")
    @classmethod
    def validar_observaciones(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor)

    @model_validator(mode="after")
    def validar_rango_fechas(self):
        _validar_rango_fechas(self.fecha_inicio, self.fecha_fin)
        return self


class MedicamentoResponse(MedicamentoBase):
    """Lo que se devuelve al cliente."""

    model_config = ConfigDict(from_attributes=True)

    id_medicamento: int
    activo: bool
