from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, DECIMAL, ForeignKey, Integer, String, Text, func, true

from app.database import Base


class Producto(Base):
    __tablename__ = "productos"
    __table_args__ = (
        CheckConstraint("stock >= 0", name="ck_productos_stock_no_negativo"),
        CheckConstraint("precio_compra >= 0", name="ck_productos_precio_compra_no_negativo"),
        CheckConstraint("precio_venta >= 0", name="ck_productos_precio_venta_no_negativo"),
    )

    id_producto = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_veterinaria = Column(
        Integer,
        ForeignKey("veterinarias.id_veterinaria"),
        nullable=False,
        index=True,
    )
    nombre_producto = Column(String(100), nullable=False)
    descripcion = Column(Text, nullable=True)
    categoria = Column(String(30), nullable=True)
    precio_compra = Column(DECIMAL(10, 2), nullable=False)
    precio_venta = Column(DECIMAL(10, 2), nullable=False)
    stock = Column(Integer, nullable=False, default=0, server_default="0")
    unidad_medida = Column(String(20), nullable=True)
    imagen_url = Column(Text, nullable=True)
    activo = Column(Boolean, nullable=False, default=True, server_default=true())
    fecha_creacion = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
