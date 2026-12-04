from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.crud.mascota import get_mascota_by_id
from app.crud.recordatorio import (
    completar_recordatorio,
    create_recordatorio,
    desactivar_recordatorio,
    get_recordatorio_by_id,
    get_recordatorios_activos_by_usuario,
    update_recordatorio,
)
from app.database import get_db
from app.models.recordatorio import Recordatorio
from app.models.usuario import Usuario
from app.schemas.recordatorio import (
    RecordatorioCompletarResponse,
    RecordatorioCreate,
    RecordatorioResponse,
    RecordatorioUpdate,
)

router = APIRouter(prefix="/recordatorios", tags=["Recordatorios"])


def get_recordatorio_del_usuario(
    db: Session, id_recordatorio: int, id_usuario: int
) -> Recordatorio:
    """Devuelve un recordatorio solo si pertenece a una mascota del usuario."""
    recordatorio = get_recordatorio_by_id(db, id_recordatorio)
    if recordatorio is None or not recordatorio.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recordatorio no encontrado",
        )
    mascota = get_mascota_by_id(db, recordatorio.id_mascota)
    if (
        mascota is None
        or mascota.id_usuario != id_usuario
        or not mascota.activo
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recordatorio no encontrado",
        )
    return recordatorio


def validar_mascota_activa_del_usuario(
    db: Session, id_usuario: int, id_mascota: int
) -> None:
    """Valida que la mascota exista, esté activa y pertenezca al usuario."""
    mascota = get_mascota_by_id(db, id_mascota)
    if mascota is None or mascota.id_usuario != id_usuario or not mascota.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La mascota indicada no existe, no te pertenece o no está activa",
        )


@router.post("", response_model=RecordatorioResponse, status_code=status.HTTP_201_CREATED)
def create_recordatorio_for_current_user(
    recordatorio_data: RecordatorioCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea un recordatorio para una mascota del usuario autenticado."""
    validar_mascota_activa_del_usuario(
        db, usuario_actual.id_usuario, recordatorio_data.id_mascota
    )
    return create_recordatorio(db, recordatorio_data)


@router.get("", response_model=list[RecordatorioResponse])
def list_my_recordatorios(
    id_mascota: Optional[int] = Query(None),
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista los recordatorios activos de las mascotas del usuario autenticado."""
    return get_recordatorios_activos_by_usuario(
        db, usuario_actual.id_usuario, id_mascota=id_mascota
    )


@router.get("/{id_recordatorio}", response_model=RecordatorioResponse)
def get_recordatorio_detail(
    id_recordatorio: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_recordatorio_del_usuario(
        db, id_recordatorio, usuario_actual.id_usuario
    )


@router.patch("/{id_recordatorio}", response_model=RecordatorioResponse)
def update_recordatorio_detail(
    id_recordatorio: int,
    recordatorio_data: RecordatorioUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Actualiza un recordatorio del usuario autenticado."""
    recordatorio = get_recordatorio_del_usuario(
        db, id_recordatorio, usuario_actual.id_usuario
    )
    datos = recordatorio_data.model_dump(exclude_unset=True)
    validar_mascota_activa_del_usuario(
        db,
        usuario_actual.id_usuario,
        datos.get("id_mascota", recordatorio.id_mascota),
    )
    return update_recordatorio(db, recordatorio, recordatorio_data)


@router.post(
    "/{id_recordatorio}/completar",
    response_model=RecordatorioCompletarResponse,
)
def complete_recordatorio(
    id_recordatorio: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Marca un recordatorio como completado y genera la próxima ocurrencia si es recurrente."""
    get_recordatorio_del_usuario(db, id_recordatorio, usuario_actual.id_usuario)
    try:
        rec, siguiente = completar_recordatorio(db, id_recordatorio)
    except ValueError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(err)
        )
    return RecordatorioCompletarResponse(recordatorio=rec, siguiente=siguiente)


@router.delete("/{id_recordatorio}", response_model=RecordatorioResponse)
def deactivate_recordatorio(
    id_recordatorio: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Desactiva un recordatorio sin borrarlo físicamente de la base de datos."""
    recordatorio = get_recordatorio_del_usuario(
        db, id_recordatorio, usuario_actual.id_usuario
    )
    return desactivar_recordatorio(db, recordatorio)
