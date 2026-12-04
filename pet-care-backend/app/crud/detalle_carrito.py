from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Session

from app.models.detalle_carrito import DetalleCarrito
from app.schemas.detalle_carrito import DetalleCarritoUpdate


def get_detalle_by_id(
    db: Session, id_detalle_carrito: int
) -> Optional[DetalleCarrito]:
    return (
        db.query(DetalleCarrito)
        .filter(DetalleCarrito.id_detalle_carrito == id_detalle_carrito)
        .first()
    )


def get_detalles_by_carrito(db: Session, id_carrito: int) -> list[DetalleCarrito]:
    return (
        db.query(DetalleCarrito)
        .filter(DetalleCarrito.id_carrito == id_carrito)
        .order_by(DetalleCarrito.id_detalle_carrito)
        .all()
    )


def get_detalle_del_producto_en_carrito(
    db: Session, id_carrito: int, id_producto: int
) -> Optional[DetalleCarrito]:
    """Busca la linea de un producto dentro de un carrito (sin duplicar lineas)."""
    return (
        db.query(DetalleCarrito)
        .filter(
            DetalleCarrito.id_carrito == id_carrito,
            DetalleCarrito.id_producto == id_producto,
        )
        .first()
    )


def create_detalle(
    db: Session,
    id_carrito: int,
    id_producto: int,
    cantidad: int,
    precio_unitario: Decimal,
) -> DetalleCarrito:
    nuevo_detalle = DetalleCarrito(
        id_carrito=id_carrito,
        id_producto=id_producto,
        cantidad=cantidad,
        precio_unitario=precio_unitario,
        subtotal=precio_unitario * cantidad,
    )
    db.add(nuevo_detalle)
    db.commit()
    db.refresh(nuevo_detalle)
    return nuevo_detalle


def update_detalle(
    db: Session,
    detalle: DetalleCarrito,
    detalle_data: DetalleCarritoUpdate,
    precio_unitario: Optional[Decimal] = None,
) -> DetalleCarrito:
    detalle.cantidad = detalle_data.cantidad
    if precio_unitario is not None:
        detalle.precio_unitario = precio_unitario
    detalle.subtotal = detalle.precio_unitario * detalle.cantidad
    db.commit()
    db.refresh(detalle)
    return detalle


def delete_detalle(db: Session, detalle: DetalleCarrito) -> None:
    db.delete(detalle)
    db.commit()
