from typing import Optional

from sqlalchemy.orm import Session

from app.models.cita_veterinaria import CitaVeterinaria
from app.models.mascota import Mascota
from app.models.profesional import Profesional
from app.schemas.cita_veterinaria import CitaVeterinariaCreate, CitaVeterinariaUpdate


def get_cita_by_id(db: Session, id_cita: int) -> Optional[CitaVeterinaria]:
    """Busca una cita por su ID."""
    return db.query(CitaVeterinaria).filter(CitaVeterinaria.id_cita == id_cita).first()


def get_citas_by_usuario(db: Session, id_usuario: int) -> list[CitaVeterinaria]:
    """Devuelve las citas de las mascotas del usuario autenticado."""
    return (
        db.query(CitaVeterinaria)
        .join(Mascota, Mascota.id_mascota == CitaVeterinaria.id_mascota)
        .filter(Mascota.id_usuario == id_usuario, Mascota.activo.is_(True))
        .order_by(CitaVeterinaria.fecha_cita)
        .all()
    )


def get_citas_by_profesional(
    db: Session, id_usuario_profesional: int
) -> list[CitaVeterinaria]:
    """Citas con los profesionales cuyo usuario autenticado coincide."""
    return (
        db.query(CitaVeterinaria)
        .join(Profesional, Profesional.id_profesional == CitaVeterinaria.id_profesional)
        .filter(
            Profesional.id_usuario == id_usuario_profesional,
        )
        .order_by(CitaVeterinaria.fecha_cita)
        .all()
    )


def get_citas_by_veterinaria(
    db: Session, id_veterinaria: int, skip: int = 0, limit: int = 100
) -> list[CitaVeterinaria]:
    """Agenda completa de una veterinaria (todos los profesionales y estados)."""
    return (
        db.query(CitaVeterinaria)
        .filter(CitaVeterinaria.id_veterinaria == id_veterinaria)
        .order_by(CitaVeterinaria.fecha_cita)
        .offset(skip)
        .limit(limit)
        .all()
    )


def create_cita(db: Session, cita_data: CitaVeterinariaCreate) -> CitaVeterinaria:
    """Crea una nueva cita veterinaria."""
    nueva_cita = CitaVeterinaria(**cita_data.model_dump())
    db.add(nueva_cita)
    db.commit()
    db.refresh(nueva_cita)
    return nueva_cita


def update_cita(
    db: Session, cita: CitaVeterinaria, cita_data: CitaVeterinariaUpdate
) -> CitaVeterinaria:
    """Actualiza solo los campos recibidos en la petición."""
    datos = cita_data.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(cita, campo, valor)
    db.commit()
    db.refresh(cita)
    return cita


def cancelar_cita(db: Session, cita: CitaVeterinaria) -> CitaVeterinaria:
    """Cancela una cita sin borrarla físicamente de la base de datos."""
    cita.estado = "cancelada"
    db.commit()
    db.refresh(cita)
    return cita
