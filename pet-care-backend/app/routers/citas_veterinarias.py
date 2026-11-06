from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.crud.cita_veterinaria import (
    cancelar_cita,
    create_cita,
    get_cita_by_id,
    get_citas_by_usuario,
    update_cita,
)
from app.crud.mascota import get_mascota_by_id
from app.crud.profesional import get_profesional_by_id
from app.crud.veterinaria import get_veterinaria_by_id
from app.database import get_db
from app.models.cita_veterinaria import CitaVeterinaria
from app.models.usuario import Usuario
from app.schemas.cita_veterinaria import (
    CitaVeterinariaCreate,
    CitaVeterinariaResponse,
    CitaVeterinariaUpdate,
)

router = APIRouter(prefix="/citas-veterinarias", tags=["Citas veterinarias"])


def get_cita_del_usuario(db: Session, id_cita: int, id_usuario: int) -> CitaVeterinaria:
    """Devuelve una cita solo si pertenece a una mascota del usuario autenticado."""
    cita = get_cita_by_id(db, id_cita)
    if cita is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    mascota = get_mascota_by_id(db, cita.id_mascota)
    if (
        mascota is None
        or mascota.id_usuario != id_usuario
        or not mascota.activo
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    return cita


def validar_referencias_activas(
    db: Session, id_usuario: int, id_mascota: int, id_profesional: int, id_veterinaria: int
) -> None:
    """Valida pertenencia de la mascota y consistencia de la atención."""
    mascota = get_mascota_by_id(db, id_mascota)
    if mascota is None or mascota.id_usuario != id_usuario or not mascota.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La mascota indicada no existe, no te pertenece o no está activa",
        )

    profesional = get_profesional_by_id(db, id_profesional)
    veterinaria = get_veterinaria_by_id(db, id_veterinaria)
    if (
        profesional is None
        or not profesional.activo
        or veterinaria is None
        or not veterinaria.activo
        or profesional.id_veterinaria != id_veterinaria
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El profesional o la veterinaria indicada no existe, no está activa o no corresponden",
        )


@router.post("", response_model=CitaVeterinariaResponse, status_code=status.HTTP_201_CREATED)
def create_cita_for_current_user(
    cita_data: CitaVeterinariaCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea una cita para una mascota del usuario autenticado."""
    validar_referencias_activas(
        db,
        usuario_actual.id_usuario,
        cita_data.id_mascota,
        cita_data.id_profesional,
        cita_data.id_veterinaria,
    )
    return create_cita(db, cita_data)


@router.get("", response_model=list[CitaVeterinariaResponse])
def list_my_citas(
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista las citas de las mascotas del usuario autenticado."""
    return get_citas_by_usuario(db, usuario_actual.id_usuario)


@router.get("/{id_cita}", response_model=CitaVeterinariaResponse)
def get_cita_detail(
    id_cita: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_cita_del_usuario(db, id_cita, usuario_actual.id_usuario)


@router.patch("/{id_cita}", response_model=CitaVeterinariaResponse)
def update_cita_detail(
    id_cita: int,
    cita_data: CitaVeterinariaUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Actualiza una cita del usuario autenticado."""
    cita = get_cita_del_usuario(db, id_cita, usuario_actual.id_usuario)
    datos = cita_data.model_dump(exclude_unset=True)
    validar_referencias_activas(
        db,
        usuario_actual.id_usuario,
        datos.get("id_mascota", cita.id_mascota),
        datos.get("id_profesional", cita.id_profesional),
        datos.get("id_veterinaria", cita.id_veterinaria),
    )
    return update_cita(db, cita, cita_data)


@router.delete("/{id_cita}", response_model=CitaVeterinariaResponse)
def cancel_cita(
    id_cita: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cancela una cita sin borrarla físicamente."""
    cita = get_cita_del_usuario(db, id_cita, usuario_actual.id_usuario)
    return cancelar_cita(db, cita)
