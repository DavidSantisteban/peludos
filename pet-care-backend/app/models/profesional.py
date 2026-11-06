from sqlalchemy import Boolean, Column, ForeignKey, Integer, String

from app.database import Base


class Profesional(Base):
    __tablename__ = "profesionales"

    id_profesional = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_veterinaria = Column(
        Integer,
        ForeignKey("veterinarias.id_veterinaria"),
        nullable=False,
        index=True,
    )
    # Cuenta de login del profesional. Nullable porque la ficha existe aunque
    # el admin todavia no le haya creado una cuenta. Una cuenta solo puede
    # estar vinculada a una ficha.
    id_usuario = Column(
        Integer,
        ForeignKey("usuarios.id_usuario"),
        nullable=True,
        unique=True,
        index=True,
    )
    nombre_completo = Column(String(100), nullable=False)
    especialidad = Column(String(50), nullable=False)
    numero_registro_profesional = Column(String(30), nullable=False)
    telefono = Column(String(20), nullable=True)
    correo_electronico = Column(String(100), nullable=True)
    activo = Column(Boolean, nullable=False, default=True)
