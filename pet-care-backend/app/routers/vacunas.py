from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.crud.mascota import get_mascota_by_id
from app.crud.recordatorio import get_recordatorio_by_id
from app.crud.vacuna import (
    create_vacuna,
    delete_vacuna,
    get_vacuna_by_id,
    get_vacunas_by_usuario,
    update_vacuna,
)
from app.database import get_db
from app.models.usuario import Usuario
from app.models.vacuna import Vacuna
from app.schemas.vacuna import VacunaCreate, VacunaResponse, VacunaUpdate

router = APIRouter(prefix="/vacunas", tags=["Vacunas"])


def get_vacuna_del_usuario(
    db: Session, id_vacuna: int, id_usuario: int
) -> Vacuna:
    """Devuelve una vacuna solo si pertenece a una mascota del usuario."""
    vacuna = get_vacuna_by_id(db, id_vacuna)
    mascota = get_mascota_by_id(db, vacuna.id_mascota) if vacuna else None
    if (
        vacuna is None
        or not vacuna.activo
        or mascota is None
        or mascota.id_usuario != id_usuario
        or not mascota.activo
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vacuna no encontrada",
        )
    return vacuna


def validar_referencias(
    db: Session,
    id_usuario: int,
    id_mascota: int,
    id_recordatorio: int | None,
) -> None:
    """Valida la mascota y la pertenencia del recordatorio opcional."""
    mascota = get_mascota_by_id(db, id_mascota)
    if mascota is None or mascota.id_usuario != id_usuario or not mascota.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La mascota indicada no existe, no te pertenece o no está activa",
        )

    if id_recordatorio is None:
        return

    recordatorio = get_recordatorio_by_id(db, id_recordatorio)
    if (
        recordatorio is None
        or not recordatorio.activo
        or recordatorio.id_mascota != id_mascota
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El recordatorio indicado no existe, no está activo o no corresponde a la mascota",
        )


def validar_fechas_actualizadas(vacuna: Vacuna, datos: dict) -> None:
    fecha_aplicacion = datos.get("fecha_aplicacion", vacuna.fecha_aplicacion)
    fecha_proxima_dosis = datos.get(
        "fecha_proxima_dosis", vacuna.fecha_proxima_dosis
    )
    if (
        fecha_proxima_dosis is not None
        and fecha_proxima_dosis < fecha_aplicacion
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="la fecha_proxima_dosis no puede ser anterior a la fecha_aplicacion",
        )


@router.post("", response_model=VacunaResponse, status_code=status.HTTP_201_CREATED)
def create_vacuna_for_current_user(
    vacuna_data: VacunaCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea una vacuna para una mascota del usuario autenticado."""
    validar_referencias(
        db,
        usuario_actual.id_usuario,
        vacuna_data.id_mascota,
        vacuna_data.id_recordatorio,
    )
    return create_vacuna(db, vacuna_data)


@router.get("", response_model=list[VacunaResponse])
def list_my_vacunas(
    id_mascota: Optional[int] = Query(None),
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista las vacunas de las mascotas del usuario autenticado."""
    return get_vacunas_by_usuario(db, usuario_actual.id_usuario, id_mascota=id_mascota)


@router.get("/{id_vacuna}", response_model=VacunaResponse)
def get_vacuna_detail(
    id_vacuna: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_vacuna_del_usuario(db, id_vacuna, usuario_actual.id_usuario)


@router.patch("/{id_vacuna}", response_model=VacunaResponse)
def update_vacuna_detail(
    id_vacuna: int,
    vacuna_data: VacunaUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Actualiza una vacuna del usuario autenticado."""
    vacuna = get_vacuna_del_usuario(db, id_vacuna, usuario_actual.id_usuario)
    datos = vacuna_data.model_dump(exclude_unset=True)
    validar_referencias(
        db,
        usuario_actual.id_usuario,
        datos.get("id_mascota", vacuna.id_mascota),
        datos.get("id_recordatorio", vacuna.id_recordatorio),
    )
    validar_fechas_actualizadas(vacuna, datos)
    return update_vacuna(db, vacuna, vacuna_data)


@router.delete("/{id_vacuna}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vacuna_detail(
    id_vacuna: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Elimina una vacuna del usuario autenticado."""
    vacuna = get_vacuna_del_usuario(db, id_vacuna, usuario_actual.id_usuario)
    delete_vacuna(db, vacuna)
