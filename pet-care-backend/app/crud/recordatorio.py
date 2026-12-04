from typing import Optional

from sqlalchemy.orm import Session

from app.models.mascota import Mascota
from app.models.recordatorio import Recordatorio
from app.schemas.recordatorio import RecordatorioCreate, RecordatorioUpdate


def get_recordatorio_by_id(
    db: Session, id_recordatorio: int
) -> Optional[Recordatorio]:
    """Busca un recordatorio por su ID."""
    return (
        db.query(Recordatorio)
        .filter(Recordatorio.id_recordatorio == id_recordatorio)
        .first()
    )


def get_recordatorios_activos_by_usuario(
    db: Session, id_usuario: int, id_mascota: Optional[int] = None
) -> list[Recordatorio]:
    """Devuelve los recordatorios activos de las mascotas del usuario autenticado."""
    query = (
        db.query(Recordatorio)
        .join(Mascota, Mascota.id_mascota == Recordatorio.id_mascota)
        .filter(
            Mascota.id_usuario == id_usuario,
            Mascota.activo.is_(True),
            Recordatorio.activo.is_(True),
        )
    )
    if id_mascota is not None:
        query = query.filter(Recordatorio.id_mascota == id_mascota)
    return query.order_by(Recordatorio.fecha_programada).all()


def create_recordatorio(
    db: Session, recordatorio_data: RecordatorioCreate
) -> Recordatorio:
    """Crea un nuevo recordatorio."""
    nuevo_recordatorio = Recordatorio(**recordatorio_data.model_dump())
    db.add(nuevo_recordatorio)
    db.commit()
    db.refresh(nuevo_recordatorio)
    return nuevo_recordatorio


def update_recordatorio(
    db: Session, recordatorio: Recordatorio, recordatorio_data: RecordatorioUpdate
) -> Recordatorio:
    """Actualiza solo los campos recibidos en la petición."""
    datos = recordatorio_data.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(recordatorio, campo, valor)
    db.commit()
    db.refresh(recordatorio)
    return recordatorio


def desactivar_recordatorio(
    db: Session, recordatorio: Recordatorio
) -> Recordatorio:
    """Soft delete: marca el recordatorio como inactivo sin borrarlo físicamente."""
    recordatorio.activo = False
    db.commit()
    db.refresh(recordatorio)
    return recordatorio
