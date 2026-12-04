from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, func, text

from app.database import Base


class CarritoCompra(Base):
    __tablename__ = "carrito_compras"
    __table_args__ = (
        # Un usuario solo puede tener un carrito activo. Los comprados y
        # abandonados quedan como historial, por eso el indice es parcial.
        Index(
            "uq_carrito_activo_por_usuario",
            "id_usuario",
            unique=True,
            sqlite_where=text("estado = 'activo'"),
            postgresql_where=text("estado = 'activo'"),
        ),
    )

    id_carrito = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_usuario = Column(
        Integer,
        ForeignKey("usuarios.id_usuario"),
        nullable=False,
        index=True,
    )
    fecha_creacion = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    estado = Column(
        String(20), nullable=False, default="activo", server_default="activo"
    )
