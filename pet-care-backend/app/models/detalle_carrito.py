from sqlalchemy import CheckConstraint, Column, DECIMAL, ForeignKey, Integer, UniqueConstraint

from app.database import Base


class DetalleCarrito(Base):
    __tablename__ = "detalle_carrito"
    __table_args__ = (
        # Un producto solo puede aparecer en una linea por carrito.
        # Al agregar de nuevo se suma la cantidad en la misma linea.
        UniqueConstraint(
            "id_carrito",
            "id_producto",
            name="uq_detalle_carrito_carrito_producto",
        ),
        CheckConstraint("cantidad >= 1", name="ck_detalle_carrito_cantidad_positiva"),
    )

    id_detalle_carrito = Column(
        Integer, primary_key=True, index=True, autoincrement=True
    )
    id_carrito = Column(
        Integer,
        ForeignKey("carrito_compras.id_carrito"),
        nullable=False,
        index=True,
    )
    id_producto = Column(
        Integer,
        ForeignKey("productos.id_producto"),
        nullable=False,
        index=True,
    )
    cantidad = Column(Integer, nullable=False, default=1, server_default="1")
    precio_unitario = Column(DECIMAL(10, 2), nullable=False)
    subtotal = Column(DECIMAL(10, 2), nullable=False)
