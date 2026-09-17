from decimal import Decimal

from pydantic import BaseModel, ConfigDict, field_validator


class DetalleCarritoCreate(BaseModel):
    id_producto: int
    cantidad: int = 1

    @field_validator("cantidad")
    @classmethod
    def validar_cantidad(cls, valor: int) -> int:
        if valor < 1:
            raise ValueError("debe ser al menos 1")
        return valor


class DetalleCarritoUpdate(BaseModel):
    cantidad: int

    @field_validator("cantidad")
    @classmethod
    def validar_cantidad(cls, valor: int) -> int:
        if valor < 1:
            raise ValueError("debe ser al menos 1")
        return valor


class DetalleCarritoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_detalle_carrito: int
    id_carrito: int
    id_producto: int
    cantidad: int
    precio_unitario: Decimal
    subtotal: Decimal
