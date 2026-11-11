from sqlalchemy import Boolean, Column, ForeignKey, Integer, String

from app.database import Base


class GestorVeterinaria(Base):
    """Encargado o recepcion de una veterinaria.

    Maneja lo operativo de SU veterinaria: agenda completa, personal,
    catalogo y pedidos. La cuenta de login puede no existir todavia
    (la ficha existe aunque el admin del sistema no la haya creado),
    con el mismo patron de Profesional.
    """

    __tablename__ = "gestores_veterinaria"

    id_gestor = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_veterinaria = Column(
        Integer,
        ForeignKey("veterinarias.id_veterinaria"),
        nullable=False,
        index=True,
    )
    # Cuenta de login del gestor. Nullable porque la ficha existe aunque
    # el admin todavia no le haya creado una cuenta. Una cuenta solo
    # puede estar vinculada a una ficha.
    id_usuario = Column(
        Integer,
        ForeignKey("usuarios.id_usuario"),
        nullable=True,
        unique=True,
        index=True,
    )
    nombre_completo = Column(String(100), nullable=False)
    telefono = Column(String(20), nullable=True)
    correo_electronico = Column(String(100), nullable=True)
    activo = Column(Boolean, nullable=False, default=True)
