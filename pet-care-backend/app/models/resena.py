from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    func,
    text,
    true,
)

from app.database import Base


class Resena(Base):
    __tablename__ = "resenas"
    __table_args__ = (
        # Una sola reseña activa por (usuario, pedido). Es un índice parcial:
        # solo aplica cuando la reseña referencia un pedido y sigue activa;
        # las reseñas sin pedido no se limitan y desactivar una reseña
        # libera el pedido para poder reseñarlo de nuevo.
        Index(
            "uq_resena_activa_por_pedido",
            "id_usuario",
            "id_pedido",
            unique=True,
            sqlite_where=text("id_pedido IS NOT NULL AND activo"),
            postgresql_where=text("id_pedido IS NOT NULL AND activo"),
        ),
        CheckConstraint(
            "calificacion >= 1 AND calificacion <= 5",
            name="ck_resenas_calificacion_rango",
        ),
    )

    id_resena = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_usuario = Column(
        Integer, ForeignKey("usuarios.id_usuario"), nullable=False, index=True
    )
    id_veterinaria = Column(
        Integer, ForeignKey("veterinarias.id_veterinaria"), nullable=False, index=True
    )
    id_pedido = Column(Integer, ForeignKey("pedidos.id_pedido"), nullable=True, index=True)
    calificacion = Column(Integer, nullable=False)
    comentario = Column(Text, nullable=True)
    fecha_creacion = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    activo = Column(Boolean, nullable=False, default=True, server_default=true())
