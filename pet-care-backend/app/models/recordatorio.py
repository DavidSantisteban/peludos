from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    false,
    func,
    true,
)

from app.database import Base


class Recordatorio(Base):
    __tablename__ = "recordatorios"

    id_recordatorio = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_mascota = Column(
        Integer,
        ForeignKey("mascotas.id_mascota"),
        nullable=False,
        index=True,
    )
    titulo = Column(String(100), nullable=False)
    descripcion = Column(Text, nullable=True)
    tipo = Column(String(30), nullable=False)
    fecha_programada = Column(DateTime(timezone=True), nullable=False)
    frecuencia = Column(String(20), nullable=True)
    notificado = Column(Boolean, nullable=False, default=False, server_default=false())
    fecha_notificacion = Column(DateTime(timezone=True), nullable=True)
    activo = Column(Boolean, nullable=False, default=True, server_default=true())
    fecha_creacion = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
