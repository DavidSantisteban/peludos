from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


def _validar_comentario(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError(
            "no puede ser una cadena vacía o solo espacios; omite el campo en su lugar"
        )
    return valor


def _validar_calificacion(valor: int) -> int:
    if not 1 <= valor <= 5:
        raise ValueError("debe estar entre 1 y 5")
    return valor


class ResenaCreate(BaseModel):
    id_veterinaria: int
    id_pedido: Optional[int] = None
    calificacion: int
    comentario: Optional[str] = None

    @field_validator("calificacion")
    @classmethod
    def validar_calificacion(cls, valor: int) -> int:
        return _validar_calificacion(valor)

    @field_validator("comentario")
    @classmethod
    def validar_comentario(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_comentario(valor)


class ResenaUpdate(BaseModel):
    calificacion: Optional[int] = None
    comentario: Optional[str] = None

    @field_validator("calificacion")
    @classmethod
    def validar_calificacion(cls, valor: Optional[int]) -> Optional[int]:
        return _validar_calificacion(valor) if valor is not None else valor

    @field_validator("comentario")
    @classmethod
    def validar_comentario(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_comentario(valor)


class ResenaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_resena: int
    id_usuario: int
    id_veterinaria: int
    id_pedido: Optional[int]
    calificacion: int
    comentario: Optional[str]
    fecha_creacion: datetime
    activo: bool
