from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.crud.gestor_veterinaria import get_gestor_by_id_usuario
from app.crud.profesional import (
    crear_cuenta_de_profesional,
    create_profesional,
    desactivar_profesional,
    get_profesional_by_id_usuario,
    get_profesionales_activos,
    get_profesionales_activos_by_veterinaria,
    update_profesional,
)
from app.crud.usuario import get_usuario_by_correo
from app.crud.veterinaria import get_veterinaria_by_id
from app.database import get_db
from app.models.gestor_veterinaria import GestorVeterinaria
from app.models.profesional import Profesional
from app.models.usuario import Usuario
from app.models.veterinaria import Veterinaria
from app.schemas.profesional import CuentaProfesionalCreate, ProfesionalCreate, ProfesionalResponse, ProfesionalUpdate

router = APIRouter(prefix="/profesionales", tags=["Profesionales"])


def get_ficha_gestor_autenticada(db: Session, usuario_actual: Usuario) -> GestorVeterinaria:
    """La ficha del gestor autenticado; 404 si su cuenta no tiene ficha."""
    ficha = get_gestor_by_id_usuario(db, usuario_actual.id_usuario)
    if ficha is None or not ficha.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El usuario autenticado no tiene una ficha de gestor",
        )
    return ficha


def get_profesional_activo(db: Session, id_profesional: int) -> Profesional:
    """Profesional visible solo si esta activo y su veterinaria tambien."""
    profesional = (
        db.query(Profesional)
        .join(Veterinaria, Veterinaria.id_veterinaria == Profesional.id_veterinaria)
        .filter(
            Profesional.id_profesional == id_profesional,
            Profesional.activo.is_(True),
            Veterinaria.activo.is_(True),
        )
        .first()
    )
    if profesional is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profesional no encontrado",
        )
    return profesional


def validar_veterinaria_activa(db: Session, id_veterinaria: int) -> None:
    """Verifica que la veterinaria asociada exista y esté activa."""
    veterinaria = get_veterinaria_by_id(db, id_veterinaria)
    if veterinaria is None or not veterinaria.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La veterinaria indicada no existe o no está activa",
        )


@router.post("", response_model=ProfesionalResponse, status_code=status.HTTP_201_CREATED)
def create_profesional_for_current_user(
    profesional_data: ProfesionalCreate,
    usuario_actual: Usuario = Depends(require_roles("gestor")),
    db: Session = Depends(get_db),
):
    """Crea un profesional de la veterinaria del gestor autenticado.

    El personal lo contrata la clinica (su gestor), no el admin del
    sistema: el payload debe apuntar a la veterinaria de la ficha.
    """
    ficha = get_ficha_gestor_autenticada(db, usuario_actual)
    if profesional_data.id_veterinaria != ficha.id_veterinaria:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo puedes crear profesionales en tu veterinaria",
        )
    validar_veterinaria_activa(db, profesional_data.id_veterinaria)
    try:
        return create_profesional(db, profesional_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pudo crear el profesional",
        )


@router.get("/me", response_model=ProfesionalResponse)
def get_my_profesional(
    usuario_actual: Usuario = Depends(require_roles("profesional")),
    db: Session = Depends(get_db),
):
    """Ficha del profesional autenticado, con su veterinaria.

    Es de solo lectura en esta entrega: correo, telefono y nombre los
    gestiona el admin.
    """
    profesional = get_profesional_by_id_usuario(db, usuario_actual.id_usuario)
    if profesional is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El usuario autenticado no tiene una ficha de profesional",
        )
    return profesional


@router.post(
    "/{id_profesional}/cuenta",
    response_model=ProfesionalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_cuenta_profesional(
    id_profesional: int,
    cuenta_data: CuentaProfesionalCreate,
    usuario_actual: Usuario = Depends(require_roles("gestor")),
    db: Session = Depends(get_db),
):
    """Crea la cuenta (rol 'profesional') de la ficha y las vincula.

    Solo el gestor de la veterinaria del profesional. La contrasena
    inicial no se envia por correo: la comparte con el profesional por
    otro canal.
    """
    profesional = get_profesional_activo(db, id_profesional)
    ficha = get_ficha_gestor_autenticada(db, usuario_actual)
    if profesional.id_veterinaria != ficha.id_veterinaria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profesional no encontrado",
        )
    if profesional.id_usuario is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El profesional ya tiene una cuenta asignada",
        )
    if (
        get_usuario_by_correo(db, cuenta_data.correo_electronico)
        is not None
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe un usuario registrado con este correo electrónico",
        )
    try:
        return crear_cuenta_de_profesional(db, profesional, cuenta_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pudo crear la cuenta del profesional",
        )


@router.get("", response_model=list[ProfesionalResponse])
def list_active_profesionales(
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista los profesionales activos."""
    del usuario_actual
    return get_profesionales_activos(db)


@router.get("/veterinaria/{id_veterinaria}", response_model=list[ProfesionalResponse])
def list_active_profesionales_by_veterinaria(
    id_veterinaria: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista los profesionales activos de una veterinaria."""
    del usuario_actual
    validar_veterinaria_activa(db, id_veterinaria)
    return get_profesionales_activos_by_veterinaria(db, id_veterinaria)


@router.get("/{id_profesional}", response_model=ProfesionalResponse)
def get_profesional_detail(
    id_profesional: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Devuelve el detalle de un profesional activo."""
    del usuario_actual
    return get_profesional_activo(db, id_profesional)


@router.patch("/{id_profesional}", response_model=ProfesionalResponse)
def update_profesional_detail(
    id_profesional: int,
    profesional_data: ProfesionalUpdate,
    usuario_actual: Usuario = Depends(require_roles("gestor")),
    db: Session = Depends(get_db),
):
    """Actualiza un profesional de la veterinaria del gestor autenticado."""
    ficha = get_ficha_gestor_autenticada(db, usuario_actual)
    profesional = get_profesional_activo(db, id_profesional)
    if profesional.id_veterinaria != ficha.id_veterinaria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profesional no encontrado",
        )
    if profesional_data.id_veterinaria is not None and profesional_data.id_veterinaria != ficha.id_veterinaria:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo puedes gestionar profesionales de tu veterinaria",
        )
    if profesional_data.id_veterinaria is not None:
        validar_veterinaria_activa(db, profesional_data.id_veterinaria)
    try:
        return update_profesional(db, profesional, profesional_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pudo actualizar el profesional",
        )


@router.delete("/{id_profesional}", response_model=ProfesionalResponse)
def deactivate_profesional_detail(
    id_profesional: int,
    usuario_actual: Usuario = Depends(require_roles("gestor")),
    db: Session = Depends(get_db),
):
    """Desactiva un profesional de la veterinaria del gestor autenticado.

    Si tiene cuenta, la cuenta se desactiva tambien.
    """
    ficha = get_ficha_gestor_autenticada(db, usuario_actual)
    profesional = get_profesional_activo(db, id_profesional)
    if profesional.id_veterinaria != ficha.id_veterinaria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profesional no encontrado",
        )
    return desactivar_profesional(db, profesional)
