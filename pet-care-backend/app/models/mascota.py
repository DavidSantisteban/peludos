from datetime import date
from decimal import Decimal
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, Column, Date, DECIMAL, ForeignKey, Integer, String, Text

from app.database import Base


class Mascota(Base):
    __tablename__ = "mascotas"
    __table_args__ = (
        CheckConstraint("peso_kg > 0", name="ck_mascotas_peso_positivo"),
    )

    id_mascota = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_usuario = Column(
        Integer,
        ForeignKey("usuarios.id_usuario"),
        nullable=False,
        index=True,
    )
    nombre = Column(String(50), nullable=False)
    especie = Column(String(30), nullable=False)
    raza = Column(String(50), nullable=False)
    sexo = Column(String(10), nullable=False)
    fecha_nacimiento = Column(Date, nullable=False)
    peso_kg = Column(DECIMAL(precision=5, scale=2), nullable=False)
    color_mascota = Column(String(30), nullable=False)
    numero_chip = Column(String(15), unique=True, nullable=True)
    foto_url = Column(Text, nullable=True)
    alergias = Column(Text, nullable=True)
    condiciones_medicas = Column(Text, nullable=True)
    activo = Column(Boolean, nullable=False, default=True)
