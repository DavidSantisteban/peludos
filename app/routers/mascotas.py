from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.crud.mascota import (
    create_mascota,
    desactivar_mascota,
    get_mascota_by_id,
    get_mascotas_activas_by_usuario,
    update_mascota,
)
from app.database import get_db
from app.models.mascota import Mascota
from app.models.usuario import Usuario
from app.schemas.mascota import MascotaCreate, MascotaResponse, MascotaUpdate
from app.core.security import get_current_user

router = APIRouter(prefix="/mascotas", tags=["Mascotas"])


def get_mascota_del_usuario(db: Session, id_mascota: int, id_usuario: int) -> Mascota:
    """Devuelve una mascota solo si pertenece al usuario autenticado."""
    mascota = (
        db.query(Mascota)
        .filter(Mascota.id_mascota == id_mascota, Mascota.id_usuario == id_usuario)
        .first()
    )
    if mascota is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Mascota no encontrada",
        )
    if not mascota.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Mascota no encontrada",
        )
    return mascota


@router.post("", response_model=MascotaResponse, status_code=status.HTTP_201_CREATED)
def create_mascota_for_current_user(
    mascota_data: MascotaCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea una mascota asociada al usuario autenticado."""
    try:
        return create_mascota(db, usuario_actual.id_usuario, mascota_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe una mascota con este número de chip",
        )


@router.get("/me", response_model=list[MascotaResponse])
def list_my_active_pets(
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista las mascotas activas del usuario autenticado."""
    return get_mascotas_activas_by_usuario(db, usuario_actual.id_usuario)


@router.get("/{id_mascota}", response_model=MascotaResponse)
def get_pet_detail(
    id_mascota: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Devuelve el detalle de una mascota solo si pertenece al usuario autenticado."""
    return get_mascota_del_usuario(db, id_mascota, usuario_actual.id_usuario)


@router.patch("/{id_mascota}", response_model=MascotaResponse)
def update_pet_detail(
    id_mascota: int,
    mascota_data: MascotaUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Actualiza la mascota del usuario autenticado."""
    mascota = get_mascota_del_usuario(db, id_mascota, usuario_actual.id_usuario)
    try:
        return update_mascota(db, mascota, mascota_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe una mascota con este número de chip",
        )


@router.delete("/{id_mascota}", response_model=MascotaResponse)
def deactivate_pet(
    id_mascota: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Desactiva una mascota sin borrarla físicamente de la base de datos."""
    mascota = get_mascota_del_usuario(db, id_mascota, usuario_actual.id_usuario)
    return desactivar_mascota(db, mascota)
