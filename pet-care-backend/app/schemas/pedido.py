from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


ESTADOS_PEDIDO = (
    "pendiente",
    "confirmado",
    "procesando",
    "enviado",
    "entregado",
    "cancelado",
)


def _validar_texto_obligatorio(valor: str, maximo: Optional[int] = None) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if maximo is not None and len(valor) > maximo:
        raise ValueError(f"no puede superar los {maximo} caracteres")
    return valor


def _validar_texto_opcional(
    valor: Optional[str], maximo: Optional[int] = None
) -> Optional[str]:
    if valor is None:
        return valor
    return _validar_texto_obligatorio(valor, maximo)


def _validar_estado(valor: str) -> str:
    valor = valor.strip().lower()
    if valor not in ESTADOS_PEDIDO:
        raise ValueError(
            "el estado solo puede ser 'pendiente', 'confirmado', 'procesando', "
            "'enviado', 'entregado' o 'cancelado'"
        )
    return valor


class PedidoCreate(BaseModel):
    id_carrito: int
    id_veterinaria: int
    metodo_pago: Optional[str] = None
    direccion_entrega: str
    notas: Optional[str] = None

    @field_validator("metodo_pago")
    @classmethod
    def validar_metodo_pago(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor, 30)

    @field_validator("direccion_entrega")
    @classmethod
    def validar_direccion_entrega(cls, valor: str) -> str:
        return _validar_texto_obligatorio(valor)

    @field_validator("notas")
    @classmethod
    def validar_notas(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor)


class PedidoUpdate(BaseModel):
    estado_pedido: Optional[str] = None
    metodo_pago: Optional[str] = None
    direccion_entrega: Optional[str] = None
    notas: Optional[str] = None
    fecha_entrega: Optional[datetime] = None

    @field_validator("estado_pedido")
    @classmethod
    def validar_estado_pedido(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_estado(valor) if valor is not None else valor

    @field_validator("metodo_pago")
    @classmethod
    def validar_metodo_pago(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor, 30)

    @field_validator("direccion_entrega")
    @classmethod
    def validar_direccion_entrega(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_obligatorio(valor) if valor is not None else valor

    @field_validator("notas")
    @classmethod
    def validar_notas(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor)


class PedidoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_pedido: int
    id_usuario: int
    id_veterinaria: int
    id_carrito: int
    fecha_pedido: datetime
    total: Decimal
    estado_pedido: str
    metodo_pago: Optional[str]
    direccion_entrega: str
    notas: Optional[str]
    fecha_entrega: Optional[datetime]
