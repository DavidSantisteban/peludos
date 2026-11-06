from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


ESTADOS_CARRITO = ("activo", "comprado", "abandonado")


class CarritoCompraCreate(BaseModel):
    pass


class CarritoCompraUpdate(BaseModel):
    """Lo que el cliente puede cambiar de su carrito.

    Solo existe una transicion: activo -> abandonado. El estado 'comprado'
    lo pone exclusivamente el flujo de pedido, y 'activo' es el estado inicial.
    """

    estado: Optional[str] = None

    @field_validator("estado")
    @classmethod
    def validar_estado(cls, valor: Optional[str]) -> Optional[str]:
        if valor is None:
            return valor
        valor = valor.strip().lower()
        if valor != "abandonado":
            raise ValueError(
                "el unico estado permitido es 'abandonado'; el carrito se crea "
                "'activo' y 'comprado' lo asigna el flujo de pedido"
            )
        return valor


class CarritoCompraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_carrito: int
    id_usuario: int
    fecha_creacion: datetime
    estado: str
