from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.crud.mascota import get_mascota_by_id
from app.crud.medicamento import (
    create_medicamento,
    desactivar_medicamento,
    get_medicamento_by_id,
    get_medicamentos_activos_by_usuario,
    update_medicamento,
)
from app.crud.recordatorio import get_recordatorio_by_id
from app.database import get_db
from app.models.medicamento import Medicamento
from app.models.usuario import Usuario
from app.schemas.medicamento import (
    MedicamentoCreate,
    MedicamentoResponse,
    MedicamentoUpdate,
)

router = APIRouter(prefix="/medicamentos", tags=["Medicamentos"])


def get_medicamento_del_usuario(
    db: Session, id_medicamento: int, id_usuario: int
) -> Medicamento:
    """Devuelve un medicamento activo de una mascota del usuario."""
    medicamento = get_medicamento_by_id(db, id_medicamento)
    mascota = (
        get_mascota_by_id(db, medicamento.id_mascota) if medicamento else None
    )
    if (
        medicamento is None
        or not medicamento.activo
        or mascota is None
        or mascota.id_usuario != id_usuario
        or not mascota.activo
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medicamento no encontrado",
        )
    return medicamento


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


def validar_fechas_actualizadas(
    medicamento: Medicamento, datos: dict
) -> None:
    fecha_inicio = datos.get("fecha_inicio", medicamento.fecha_inicio)
    fecha_fin = datos.get("fecha_fin", medicamento.fecha_fin)
    if fecha_fin is not None and fecha_fin < fecha_inicio:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="la fecha_fin no puede ser anterior a la fecha_inicio",
        )


@router.post("", response_model=MedicamentoResponse, status_code=status.HTTP_201_CREATED)
def create_medicamento_for_current_user(
    medicamento_data: MedicamentoCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea un medicamento para una mascota del usuario autenticado."""
    validar_referencias(
        db,
        usuario_actual.id_usuario,
        medicamento_data.id_mascota,
        medicamento_data.id_recordatorio,
    )
    return create_medicamento(db, medicamento_data)


@router.get("", response_model=list[MedicamentoResponse])
def list_my_medicamentos(
    id_mascota: Optional[int] = Query(None),
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista los medicamentos activos de las mascotas del usuario."""
    return get_medicamentos_activos_by_usuario(
        db, usuario_actual.id_usuario, id_mascota=id_mascota
    )


@router.get("/{id_medicamento}", response_model=MedicamentoResponse)
def get_medicamento_detail(
    id_medicamento: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_medicamento_del_usuario(
        db, id_medicamento, usuario_actual.id_usuario
    )


@router.patch("/{id_medicamento}", response_model=MedicamentoResponse)
def update_medicamento_detail(
    id_medicamento: int,
    medicamento_data: MedicamentoUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Actualiza un medicamento del usuario autenticado."""
    medicamento = get_medicamento_del_usuario(
        db, id_medicamento, usuario_actual.id_usuario
    )
    datos = medicamento_data.model_dump(exclude_unset=True)
    validar_referencias(
        db,
        usuario_actual.id_usuario,
        datos.get("id_mascota", medicamento.id_mascota),
        datos.get("id_recordatorio", medicamento.id_recordatorio),
    )
    validar_fechas_actualizadas(medicamento, datos)
    return update_medicamento(db, medicamento, medicamento_data)


@router.delete("/{id_medicamento}", response_model=MedicamentoResponse)
def deactivate_medicamento(
    id_medicamento: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Desactiva un medicamento sin borrarlo físicamente."""
    medicamento = get_medicamento_del_usuario(
        db, id_medicamento, usuario_actual.id_usuario
    )
    return desactivar_medicamento(db, medicamento)
