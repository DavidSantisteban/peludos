from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, func

from app.database import Base


class CitaVeterinaria(Base):
    __tablename__ = "citas_veterinarias"

    id_cita = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_mascota = Column(
        Integer,
        ForeignKey("mascotas.id_mascota"),
        nullable=False,
        index=True,
    )
    id_profesional = Column(
        Integer,
        ForeignKey("profesionales.id_profesional"),
        nullable=False,
        index=True,
    )
    id_veterinaria = Column(
        Integer,
        ForeignKey("veterinarias.id_veterinaria"),
        nullable=False,
        index=True,
    )
    fecha_cita = Column(DateTime, nullable=False)
    motivo = Column(String(200), nullable=False)
    estado = Column(
        String(20), nullable=False, default="programada", server_default="programada"
    )
    notas = Column(Text, nullable=True)
    fecha_creacion = Column(DateTime, nullable=False, server_default=func.now())
