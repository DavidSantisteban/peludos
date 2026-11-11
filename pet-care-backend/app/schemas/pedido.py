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


class PedidoClienteUpdate(BaseModel):
    """Lo que el cliente puede actualizar de su propio pedido.

    El estado, la fecha de entrega y los campos administrativos no estan aqui.
    El estado lo gestiona el admin via PATCH /pedidos/{id}/estado.
    """

    model_config = ConfigDict(extra="forbid")

    metodo_pago: Optional[str] = None
    direccion_entrega: Optional[str] = None
    notas: Optional[str] = None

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


class PedidoEstadoUpdate(BaseModel):
    """Lo que recibe el admin para cambiar el estado de un pedido."""

    estado_pedido: str

    @field_validator("estado_pedido")
    @classmethod
    def validar_estado_pedido(cls, valor: str) -> str:
        return _validar_estado(valor)


class PedidoItemResponse(BaseModel):
    """Linea del carrito asociado, con el nombre del producto resuelto."""

    id_producto: int
    nombre_producto: str
    cantidad: int
    precio_unitario: Decimal
    subtotal: Decimal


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
    # Enriquecidos por el router (viven fuera de la tabla pedidos):
    # las lineas del carrito y el nombre de quien compro.
    items: list[PedidoItemResponse] = []
    cliente_nombre: Optional[str] = None
