from typing import Optional

from sqlalchemy.orm import Session

from app.models.mascota import Mascota
from app.models.medicamento import Medicamento
from app.schemas.medicamento import MedicamentoCreate, MedicamentoUpdate


def get_medicamento_by_id(
    db: Session, id_medicamento: int
) -> Optional[Medicamento]:
    """Busca un medicamento por su ID."""
    return (
        db.query(Medicamento)
        .filter(Medicamento.id_medicamento == id_medicamento)
        .first()
    )


def get_medicamentos_activos_by_usuario(
    db: Session, id_usuario: int, id_mascota: Optional[int] = None
) -> list[Medicamento]:
    """Devuelve los medicamentos activos de las mascotas del usuario."""
    query = (
        db.query(Medicamento)
        .join(Mascota, Mascota.id_mascota == Medicamento.id_mascota)
        .filter(
            Mascota.id_usuario == id_usuario,
            Mascota.activo.is_(True),
            Medicamento.activo.is_(True),
        )
    )
    if id_mascota is not None:
        query = query.filter(Medicamento.id_mascota == id_mascota)
    return query.order_by(Medicamento.fecha_inicio).all()


def create_medicamento(
    db: Session, medicamento_data: MedicamentoCreate
) -> Medicamento:
    """Crea un nuevo medicamento."""
    nuevo_medicamento = Medicamento(**medicamento_data.model_dump())
    db.add(nuevo_medicamento)
    db.commit()
    db.refresh(nuevo_medicamento)
    return nuevo_medicamento


def update_medicamento(
    db: Session,
    medicamento: Medicamento,
    medicamento_data: MedicamentoUpdate,
) -> Medicamento:
    """Actualiza solo los campos recibidos en la petición."""
    datos = medicamento_data.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(medicamento, campo, valor)
    db.commit()
    db.refresh(medicamento)
    return medicamento


def desactivar_medicamento(db: Session, medicamento: Medicamento) -> Medicamento:
    """Desactiva un medicamento sin borrarlo físicamente."""
    medicamento.activo = False
    db.commit()
    db.refresh(medicamento)
    return medicamento
