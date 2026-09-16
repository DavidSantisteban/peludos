from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.crud.veterinaria import (
    create_veterinaria,
    desactivar_veterinaria,
    get_veterinaria_by_id,
    get_veterinarias_activas,
    update_veterinaria,
)
from app.database import get_db
from app.models.usuario import Usuario
from app.models.veterinaria import Veterinaria
from app.schemas.veterinaria import VeterinariaCreate, VeterinariaResponse, VeterinariaUpdate

router = APIRouter(prefix="/veterinarias", tags=["Veterinarias"])

ROLES_GESTION_VETERINARIAS = ("veterinario", "administrador")


def get_veterinaria_activa(db: Session, id_veterinaria: int) -> Veterinaria:
    """Devuelve una veterinaria solo si está activa."""
    veterinaria = db.query(Veterinaria).filter(Veterinaria.id_veterinaria == id_veterinaria).first()
    if veterinaria is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Veterinaria no encontrada",
        )
    if not veterinaria.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Veterinaria no encontrada",
        )
    return veterinaria


@router.post("", response_model=VeterinariaResponse, status_code=status.HTTP_201_CREATED)
def create_veterinaria_for_current_user(
    veterinaria_data: VeterinariaCreate,
    usuario_actual: Usuario = Depends(require_roles(*ROLES_GESTION_VETERINARIAS)),
    db: Session = Depends(get_db),
):
    """Crea una veterinaria. Solo veterinarios o administradores pueden hacerlo."""
    del usuario_actual
    return create_veterinaria(db, veterinaria_data)


@router.get("", response_model=list[VeterinariaResponse])
def list_active_veterinarias(
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista las veterinarias activas."""
    del usuario_actual
    return get_veterinarias_activas(db)


@router.get("/{id_veterinaria}", response_model=VeterinariaResponse)
def get_veterinaria_detail(
    id_veterinaria: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Devuelve el detalle de una veterinaria activa."""
    del usuario_actual
    return get_veterinaria_activa(db, id_veterinaria)


@router.patch("/{id_veterinaria}", response_model=VeterinariaResponse)
def update_veterinaria_detail(
    id_veterinaria: int,
    veterinaria_data: VeterinariaUpdate,
    usuario_actual: Usuario = Depends(require_roles(*ROLES_GESTION_VETERINARIAS)),
    db: Session = Depends(get_db),
):
    """Actualiza la veterinaria activa. Solo veterinarios o administradores pueden hacerlo."""
    del usuario_actual
    veterinaria = get_veterinaria_activa(db, id_veterinaria)
    return update_veterinaria(db, veterinaria, veterinaria_data)


@router.delete("/{id_veterinaria}", response_model=VeterinariaResponse)
def deactivate_veterinaria_detail(
    id_veterinaria: int,
    usuario_actual: Usuario = Depends(require_roles(*ROLES_GESTION_VETERINARIAS)),
    db: Session = Depends(get_db),
):
    """Desactiva una veterinaria sin borrarla físicamente de la base de datos.

    Solo veterinarios o administradores pueden hacerlo.
    """
    del usuario_actual
    veterinaria = get_veterinaria_activa(db, id_veterinaria)
    return desactivar_veterinaria(db, veterinaria)
