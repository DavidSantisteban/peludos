from decimal import Decimal
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.resena import Resena
from app.models.veterinaria import Veterinaria
from app.schemas.resena import ResenaCreate, ResenaUpdate


def get_resena_by_id(db: Session, id_resena: int) -> Optional[Resena]:
    return db.query(Resena).filter(Resena.id_resena == id_resena).first()


def get_resenas_activas_by_veterinaria(
    db: Session, id_veterinaria: int
) -> list[Resena]:
    return (
        db.query(Resena)
        .filter(
            Resena.id_veterinaria == id_veterinaria,
            Resena.activo.is_(True),
        )
        .order_by(Resena.fecha_creacion.desc())
        .all()
    )


def actualizar_calificacion_promedio(db: Session, id_veterinaria: int) -> None:
    promedio = (
        db.query(func.avg(Resena.calificacion))
        .filter(
            Resena.id_veterinaria == id_veterinaria,
            Resena.activo.is_(True),
        )
        .scalar()
    )
    veterinaria = db.query(Veterinaria).filter_by(id_veterinaria=id_veterinaria).one()
    veterinaria.calificacion_promedio = (
        Decimal(str(promedio)).quantize(Decimal("0.01"))
        if promedio is not None
        else Decimal("0.00")
    )


def create_resena(
    db: Session, id_usuario: int, resena_data: ResenaCreate
) -> Resena:
    nueva_resena = Resena(id_usuario=id_usuario, **resena_data.model_dump())
    db.add(nueva_resena)
    db.flush()
    actualizar_calificacion_promedio(db, nueva_resena.id_veterinaria)
    db.commit()
    db.refresh(nueva_resena)
    return nueva_resena


def update_resena(db: Session, resena: Resena, resena_data: ResenaUpdate) -> Resena:
    for campo, valor in resena_data.model_dump(exclude_unset=True).items():
        setattr(resena, campo, valor)
    db.flush()
    actualizar_calificacion_promedio(db, resena.id_veterinaria)
    db.commit()
    db.refresh(resena)
    return resena


def desactivar_resena(db: Session, resena: Resena) -> Resena:
    resena.activo = False
    db.flush()
    actualizar_calificacion_promedio(db, resena.id_veterinaria)
    db.commit()
    db.refresh(resena)
    return resena
