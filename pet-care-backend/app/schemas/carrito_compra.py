from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


ESTADOS_CARRITO = ("activo", "comprado", "abandonado")


class CarritoCompraCreate(BaseModel):
    pass


class CarritoCompraUpdate(BaseModel):
    estado: Optional[str] = None

    @field_validator("estado")
    @classmethod
    def validar_estado(cls, valor: Optional[str]) -> Optional[str]:
        if valor is None:
            return valor
        valor = valor.strip().lower()
        if valor not in ESTADOS_CARRITO:
            raise ValueError(
                "el estado solo puede ser 'activo', 'comprado' o 'abandonado'"
            )
        return valor


class CarritoCompraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_carrito: int
    id_usuario: int
    fecha_creacion: datetime
    estado: str
