from typing import Optional

from sqlalchemy.orm import Session

from app.models.mascota import Mascota
from app.schemas.mascota import MascotaCreate, MascotaUpdate


def get_mascota_by_id(db: Session, id_mascota: int) -> Optional[Mascota]:
    """Busca una mascota por su ID."""
    return db.query(Mascota).filter(Mascota.id_mascota == id_mascota).first()


def get_mascotas_activas_by_usuario(db: Session, id_usuario: int) -> list[Mascota]:
    """Devuelve las mascotas activas del usuario autenticado."""
    return (
        db.query(Mascota)
        .filter(Mascota.id_usuario == id_usuario, Mascota.activo.is_(True))
        .all()
    )


def create_mascota(db: Session, id_usuario: int, mascota_data: MascotaCreate) -> Mascota:
    """Crea una nueva mascota asociada a un usuario."""
    nueva_mascota = Mascota(id_usuario=id_usuario, **mascota_data.model_dump())
    db.add(nueva_mascota)
    db.commit()
    db.refresh(nueva_mascota)
    return nueva_mascota


def update_mascota(
    db: Session, mascota: Mascota, mascota_data: MascotaUpdate
) -> Mascota:
    """Actualiza solo los campos recibidos en la petición."""
    datos = mascota_data.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(mascota, campo, valor)
    db.commit()
    db.refresh(mascota)
    return mascota


def desactivar_mascota(db: Session, mascota: Mascota) -> Mascota:
    """Soft delete: marca la mascota como inactiva sin borrar físicamente el registro."""
    mascota.activo = False
    db.commit()
    db.refresh(mascota)
    return mascota
