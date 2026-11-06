from typing import Optional

from sqlalchemy.orm import Session

from app.models.carrito_compra import CarritoCompra
from app.schemas.carrito_compra import CarritoCompraCreate, CarritoCompraUpdate


def get_carrito_by_id(db: Session, id_carrito: int) -> Optional[CarritoCompra]:
    return db.query(CarritoCompra).filter(CarritoCompra.id_carrito == id_carrito).first()


def get_carritos_by_usuario(db: Session, id_usuario: int) -> list[CarritoCompra]:
    return (
        db.query(CarritoCompra)
        .filter(CarritoCompra.id_usuario == id_usuario)
        .order_by(CarritoCompra.fecha_creacion.desc())
        .all()
    )


def create_carrito(
    db: Session, id_usuario: int, carrito_data: CarritoCompraCreate
) -> CarritoCompra:
    nuevo_carrito = CarritoCompra(
        id_usuario=id_usuario, **carrito_data.model_dump(exclude_unset=True)
    )
    db.add(nuevo_carrito)
    db.commit()
    db.refresh(nuevo_carrito)
    return nuevo_carrito


def get_carrito_activo_by_usuario(
    db: Session, id_usuario: int
) -> Optional[CarritoCompra]:
    """Devuelve el unico carrito activo del usuario, si existe."""
    return (
        db.query(CarritoCompra)
        .filter(CarritoCompra.id_usuario == id_usuario, CarritoCompra.estado == "activo")
        .first()
    )


def update_carrito(
    db: Session, carrito: CarritoCompra, carrito_data: CarritoCompraUpdate
) -> CarritoCompra:
    for campo, valor in carrito_data.model_dump(exclude_unset=True).items():
        setattr(carrito, campo, valor)
    db.commit()
    db.refresh(carrito)
    return carrito
