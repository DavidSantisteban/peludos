from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


def _validar_obligatorio(valor: str, maximo: int) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > maximo:
        raise ValueError(f"no puede superar los {maximo} caracteres")
    return valor


def _validar_opcional(valor: Optional[str], maximo: Optional[int] = None) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError(
            "no puede ser una cadena vacía o solo espacios; omite el campo en su lugar"
        )
    if maximo is not None and len(valor) > maximo:
        raise ValueError(f"no puede superar los {maximo} caracteres")
    return valor


def _validar_precio(valor: Decimal) -> Decimal:
    if valor < 0:
        raise ValueError("no puede ser negativo")
    return valor


def _validar_stock(valor: int) -> int:
    if valor < 0:
        raise ValueError("no puede ser negativo")
    return valor


class ProductoBase(BaseModel):
    id_veterinaria: int
    nombre_producto: str
    descripcion: Optional[str] = None
    categoria: Optional[str] = None
    precio_compra: Decimal
    precio_venta: Decimal
    stock: int = 0
    unidad_medida: Optional[str] = None
    imagen_url: Optional[str] = None

    @field_validator("nombre_producto")
    @classmethod
    def validar_nombre_producto(cls, valor: str) -> str:
        return _validar_obligatorio(valor, 100)

    @field_validator("descripcion", "imagen_url")
    @classmethod
    def validar_texto_largo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_opcional(valor)

    @field_validator("categoria")
    @classmethod
    def validar_categoria(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_opcional(valor, 30)

    @field_validator("unidad_medida")
    @classmethod
    def validar_unidad_medida(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_opcional(valor, 20)

    @field_validator("precio_compra", "precio_venta")
    @classmethod
    def validar_precios(cls, valor: Decimal) -> Decimal:
        return _validar_precio(valor)

    @field_validator("stock")
    @classmethod
    def validar_stock(cls, valor: int) -> int:
        return _validar_stock(valor)


class ProductoCreate(ProductoBase):
    pass


class ProductoUpdate(BaseModel):
    id_veterinaria: Optional[int] = None
    nombre_producto: Optional[str] = None
    descripcion: Optional[str] = None
    categoria: Optional[str] = None
    precio_compra: Optional[Decimal] = None
    precio_venta: Optional[Decimal] = None
    stock: Optional[int] = None
    unidad_medida: Optional[str] = None
    imagen_url: Optional[str] = None

    @field_validator("nombre_producto")
    @classmethod
    def validar_nombre_producto(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_obligatorio(valor, 100) if valor is not None else valor

    @field_validator("descripcion", "imagen_url")
    @classmethod
    def validar_texto_largo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_opcional(valor)

    @field_validator("categoria")
    @classmethod
    def validar_categoria(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_opcional(valor, 30)

    @field_validator("unidad_medida")
    @classmethod
    def validar_unidad_medida(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_opcional(valor, 20)

    @field_validator("precio_compra", "precio_venta")
    @classmethod
    def validar_precios(cls, valor: Optional[Decimal]) -> Optional[Decimal]:
        return _validar_precio(valor) if valor is not None else valor

    @field_validator("stock")
    @classmethod
    def validar_stock(cls, valor: Optional[int]) -> Optional[int]:
        return _validar_stock(valor) if valor is not None else valor


class ProductoPublicoResponse(BaseModel):
    """Vista pública del catálogo: nunca expone precio_compra."""

    model_config = ConfigDict(from_attributes=True)

    id_producto: int
    id_veterinaria: int
    nombre_producto: str
    descripcion: Optional[str] = None
    categoria: Optional[str] = None
    precio_venta: Decimal
    stock: int
    unidad_medida: Optional[str] = None
    imagen_url: Optional[str] = None
    activo: bool
    fecha_creacion: datetime


class ProductoResponse(ProductoBase):
    model_config = ConfigDict(from_attributes=True)

    id_producto: int
    activo: bool
    fecha_creacion: datetime
