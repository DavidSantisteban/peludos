from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text, func, select, text
from sqlalchemy.orm import column_property

from app.database import Base
from app.models.mascota import Mascota


class CitaVeterinaria(Base):
    __tablename__ = "citas_veterinarias"
    __table_args__ = (
        Index("ix_citas_veterinarias_vet_fecha", "id_veterinaria", "fecha_cita"),
        Index(
            "uq_cita_activa_profesional_fecha",
            "id_profesional",
            "fecha_cita",
            unique=True,
            sqlite_where=text("estado IN ('programada', 'confirmada')"),
            postgresql_where=text("estado IN ('programada', 'confirmada')"),
        ),
    )

    id_cita = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_mascota = Column(
        Integer,
        ForeignKey("mascotas.id_mascota"),
        nullable=False,
        index=True,
    )
    # Nombre de la mascota resuelto en la misma consulta (subquery):
    # los listados de citas no traen el nombre, y el profesional no puede
    # leer fichas ajenas, asi que la UI mostraria "Mascota #N".
    mascota_nombre = column_property(
        select(Mascota.nombre)
        .where(Mascota.id_mascota == id_mascota)
        # sin esto, cuando la consulta externa ya trae mascotas (join del
        # listado del cliente) la auto-correlacion quita el FROM del subquery
        .correlate_except(Mascota)
        .scalar_subquery()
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
    fecha_cita = Column(DateTime(timezone=True), nullable=False)
    motivo = Column(String(200), nullable=False)
    estado = Column(
        String(20), nullable=False, default="programada", server_default="programada"
    )
    notas = Column(Text, nullable=True)
    fecha_creacion = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
