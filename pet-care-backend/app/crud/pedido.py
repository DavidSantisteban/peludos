from typing import Optional

from sqlalchemy.orm import Session

from app.models.pedido import Pedido
from app.schemas.pedido import PedidoClienteUpdate


def get_pedido_by_id(db: Session, id_pedido: int) -> Optional[Pedido]:
    return db.query(Pedido).filter(Pedido.id_pedido == id_pedido).first()


def get_pedidos_by_usuario(db: Session, id_usuario: int) -> list[Pedido]:
    return (
        db.query(Pedido)
        .filter(Pedido.id_usuario == id_usuario)
        .order_by(Pedido.fecha_pedido.desc())
        .all()
    )


def get_pedidos_todos(db: Session, skip: int = 0, limit: int = 100) -> list[Pedido]:
    """Listado global para el panel de administracion, paginado."""
    return (
        db.query(Pedido)
        .order_by(Pedido.fecha_pedido.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_pedidos_by_veterinaria(db: Session, id_veterinaria: int) -> list[Pedido]:
    """Pedidos de una veterinaria, para que su personal los despache."""
    return (
        db.query(Pedido)
        .filter(Pedido.id_veterinaria == id_veterinaria)
        .order_by(Pedido.fecha_pedido.desc())
        .all()
    )


def update_pedido(
    db: Session, pedido: Pedido, pedido_data: PedidoClienteUpdate
) -> Pedido:
    for campo, valor in pedido_data.model_dump(exclude_unset=True).items():
        setattr(pedido, campo, valor)
    db.commit()
    db.refresh(pedido)
    return pedido
