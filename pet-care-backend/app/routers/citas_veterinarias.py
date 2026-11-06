from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.crud.cita_veterinaria import (
    cancelar_cita,
    create_cita,
    get_cita_by_id,
    get_citas_by_usuario,
    get_citas_by_profesional,
    update_cita,
)
from app.crud.mascota import get_mascota_by_id
from app.crud.profesional import get_profesional_by_id, get_profesional_by_id_usuario
from app.crud.veterinaria import get_veterinaria_by_id
from app.database import get_db
from app.models.cita_veterinaria import CitaVeterinaria
from app.models.usuario import Usuario
from app.schemas.cita_veterinaria import (
    CitaContactoResponse,
    CitaEstadoUpdate,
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


def get_cita_del_profesional(
    db: Session, id_cita: int, id_usuario_profesional: int
) -> CitaVeterinaria:
    """Devuelve una cita solo si el profesional asignado es el usuario autenticado."""
    cita = get_cita_by_id(db, id_cita)
    if cita is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    profesional = get_profesional_by_id(db, cita.id_profesional)
    if (
        profesional is None
        or profesional.id_usuario != id_usuario_profesional
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    return cita


def participantes_de_cita(db: Session, cita: CitaVeterinaria) -> tuple[int, int | None]:
    """IDs de usuario (cliente, profesional). El profesional puede no tener cuenta."""
    mascota = get_mascota_by_id(db, cita.id_mascota)
    profesional = get_profesional_by_id(db, cita.id_profesional)
    cliente = mascota.id_usuario if mascota and mascota.activo else None
    profesional_usuario = (
        profesional.id_usuario
        if profesional is not None and profesional.activo
        else None
    )
    return (cliente, profesional_usuario)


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


@router.get("/mias", response_model=list[CitaVeterinariaResponse])
def list_my_citas_profesional(
    usuario_actual: Usuario = Depends(require_roles("profesional")),
    db: Session = Depends(get_db),
):
    """Citas asignadas al profesional autenticado."""
    return get_citas_by_profesional(db, usuario_actual.id_usuario)


@router.get("/mias/{id_cita}", response_model=CitaVeterinariaResponse)
def get_my_cita_profesional(
    id_cita: int,
    usuario_actual: Usuario = Depends(require_roles("profesional")),
    db: Session = Depends(get_db),
):
    """Detalle de una cita asignada al profesional autenticado."""
    return get_cita_del_profesional(db, id_cita, usuario_actual.id_usuario)


@router.patch("/{id_cita}/estado", response_model=CitaVeterinariaResponse)
def update_cita_estado(
    id_cita: int,
    estado_data: CitaEstadoUpdate,
    usuario_actual: Usuario = Depends(require_roles("profesional", "administrador")),
    db: Session = Depends(get_db),
):
    """Cambia el estado de una cita.

    El profesional asignado solo edita sus propias citas. El administrador
    puede cambiar las de todos.
    """
    cita = get_cita_by_id(db, id_cita)
    if cita is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    profesional = get_profesional_by_id(db, cita.id_profesional)
    es_profesional_asignado = (
        profesional is not None
        and profesional.id_usuario == usuario_actual.id_usuario
    )
    es_admin = usuario_actual.rol == "administrador"
    if not (es_profesional_asignado or es_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el profesional asignado o un administrador puede cambiar el estado de la cita",
        )
    cita.estado = estado_data.estado
    db.commit()
    db.refresh(cita)
    return cita


@router.get("/{id_cita}/contacto", response_model=CitaContactoResponse)
def get_contacto_de_cita(
    id_cita: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """IDs de contraparte para abrir la conversacion de una cita.

    Solo el cliente de la mascota o el profesional asignado. La contraparte
    profesional puede ser None si el admin todavia no le creo cuenta.
    """
    cita = get_cita_by_id(db, id_cita)
    if cita is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    id_cliente, id_profesional_usuario = participantes_de_cita(db, cita)
    autorizado = (
        usuario_actual.rol == "administrador"
        or id_cliente == usuario_actual.id_usuario
        or id_profesional_usuario == usuario_actual.id_usuario
    )
    if not autorizado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    return CitaContactoResponse(
        id_cita=cita.id_cita,
        id_usuario_cliente=id_cliente,
        id_usuario_profesional=id_profesional_usuario,
        id_profesional=cita.id_profesional,
        id_veterinaria=cita.id_veterinaria,
    )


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
