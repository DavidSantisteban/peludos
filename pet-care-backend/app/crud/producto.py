from typing import Optional

from sqlalchemy.orm import Session

from app.models.producto import Producto
from app.models.veterinaria import Veterinaria
from app.schemas.producto import ProductoCreate, ProductoUpdate


def get_producto_by_id(db: Session, id_producto: int) -> Optional[Producto]:
    return db.query(Producto).filter(Producto.id_producto == id_producto).first()


def get_productos_activos(
    db: Session, skip: int = 0, limit: int = 100
) -> list[Producto]:
    """Solo productos activos de veterinarias activas."""
    return (
        db.query(Producto)
        .join(Veterinaria, Veterinaria.id_veterinaria == Producto.id_veterinaria)
        .filter(Producto.activo.is_(True), Veterinaria.activo.is_(True))
        .order_by(Producto.id_producto)
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_productos_activos_by_veterinaria(
    db: Session, id_veterinaria: int
) -> list[Producto]:
    """Productos activos de una veterinaria activa (para su gestor)."""
    return (
        db.query(Producto)
        .join(Veterinaria, Veterinaria.id_veterinaria == Producto.id_veterinaria)
        .filter(
            Producto.id_veterinaria == id_veterinaria,
            Producto.activo.is_(True),
            Veterinaria.activo.is_(True),
        )
        .all()
    )


def create_producto(db: Session, producto_data: ProductoCreate) -> Producto:
    nuevo_producto = Producto(**producto_data.model_dump())
    db.add(nuevo_producto)
    db.commit()
    db.refresh(nuevo_producto)
    return nuevo_producto


def update_producto(
    db: Session, producto: Producto, producto_data: ProductoUpdate
) -> Producto:
    for campo, valor in producto_data.model_dump(exclude_unset=True).items():
        setattr(producto, campo, valor)
    db.commit()
    db.refresh(producto)
    return producto


def desactivar_producto(db: Session, producto: Producto) -> Producto:
    producto.activo = False
    db.commit()
    db.refresh(producto)
    return producto
