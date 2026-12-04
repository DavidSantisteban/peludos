from typing import Optional

from sqlalchemy.orm import Session

from app.models.mascota import Mascota
from app.models.vacuna import Vacuna
from app.schemas.vacuna import VacunaCreate, VacunaUpdate


def get_vacuna_by_id(db: Session, id_vacuna: int) -> Optional[Vacuna]:
    """Busca una vacuna por su ID."""
    return db.query(Vacuna).filter(Vacuna.id_vacuna == id_vacuna).first()


def get_vacunas_by_usuario(
    db: Session, id_usuario: int, id_mascota: Optional[int] = None
) -> list[Vacuna]:
    """Devuelve las vacunas activas de las mascotas activas del usuario autenticado."""
    query = (
        db.query(Vacuna)
        .join(Mascota, Mascota.id_mascota == Vacuna.id_mascota)
        .filter(
            Mascota.id_usuario == id_usuario,
            Mascota.activo.is_(True),
            Vacuna.activo.is_(True),
        )
    )
    if id_mascota is not None:
        query = query.filter(Vacuna.id_mascota == id_mascota)
    return query.order_by(Vacuna.fecha_aplicacion).all()


def create_vacuna(db: Session, vacuna_data: VacunaCreate) -> Vacuna:
    """Crea una nueva vacuna."""
    nueva_vacuna = Vacuna(**vacuna_data.model_dump())
    db.add(nueva_vacuna)
    db.commit()
    db.refresh(nueva_vacuna)
    return nueva_vacuna


def update_vacuna(
    db: Session, vacuna: Vacuna, vacuna_data: VacunaUpdate
) -> Vacuna:
    """Actualiza solo los campos recibidos en la petición."""
    datos = vacuna_data.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(vacuna, campo, valor)
    db.commit()
    db.refresh(vacuna)
    return vacuna


def delete_vacuna(db: Session, vacuna: Vacuna) -> None:
    """Soft delete: marca la vacuna como inactiva sin borrarla físicamente."""
    vacuna.activo = False
    db.commit()
