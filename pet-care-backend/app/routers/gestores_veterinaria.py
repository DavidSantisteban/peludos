from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.crud.gestor_veterinaria import (
    crear_cuenta_de_gestor,
    create_gestor,
    desactivar_gestor,
    get_gestor_by_id_usuario,
    get_gestores_activos,
    get_gestores_activos_by_veterinaria,
    update_gestor,
)
from app.crud.usuario import get_usuario_by_correo
from app.crud.veterinaria import get_veterinaria_by_id
from app.database import get_db
from app.models.gestor_veterinaria import GestorVeterinaria
from app.models.usuario import Usuario
from app.models.veterinaria import Veterinaria
from app.schemas.gestor_veterinaria import (
    CuentaGestorCreate,
    GestorVeterinariaCreate,
    GestorVeterinariaResponse,
    GestorVeterinariaUpdate,
)

router = APIRouter(prefix="/gestores-veterinaria", tags=["Gestores de veterinaria"])


def get_gestor_activo(db: Session, id_gestor: int) -> GestorVeterinaria:
    """Gestor visible solo si esta activo y su veterinaria tambien."""
    gestor = (
        db.query(GestorVeterinaria)
        .join(Veterinaria, Veterinaria.id_veterinaria == GestorVeterinaria.id_veterinaria)
        .filter(
            GestorVeterinaria.id_gestor == id_gestor,
            GestorVeterinaria.activo.is_(True),
            Veterinaria.activo.is_(True),
        )
        .first()
    )
    if gestor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gestor no encontrado",
        )
    return gestor


def validar_veterinaria_activa(db: Session, id_veterinaria: int) -> None:
    """Verifica que la veterinaria asociada exista y este activa."""
    veterinaria = get_veterinaria_by_id(db, id_veterinaria)
    if veterinaria is None or not veterinaria.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La veterinaria indicada no existe o no está activa",
        )


@router.post("", response_model=GestorVeterinariaResponse, status_code=status.HTTP_201_CREATED)
def create_gestor_veterinaria(
    gestor_data: GestorVeterinariaCreate,
    _administrador: Usuario = Depends(require_roles("administrador")),
    db: Session = Depends(get_db),
):
    """Crea la ficha de un gestor de veterinaria. Solo administradores.

    El admin del sistema crea la veterinaria y su primer gestor; el
    dia a dia de la clinica (personal, catalogo, agenda) lo maneja el
    gestor, no el admin.
    """
    del _administrador
    validar_veterinaria_activa(db, gestor_data.id_veterinaria)
    try:
        return create_gestor(db, gestor_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pudo crear el gestor",
        )


@router.get("/me", response_model=GestorVeterinariaResponse)
def get_my_gestor(
    usuario_actual: Usuario = Depends(require_roles("gestor")),
    db: Session = Depends(get_db),
):
    """Ficha del gestor autenticado, con su veterinaria."""
    gestor = get_gestor_by_id_usuario(db, usuario_actual.id_usuario)
    if gestor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El usuario autenticado no tiene una ficha de gestor",
        )
    return gestor


@router.post(
    "/{id_gestor}/cuenta",
    response_model=GestorVeterinariaResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_cuenta_gestor(
    id_gestor: int,
    cuenta_data: CuentaGestorCreate,
    _administrador: Usuario = Depends(require_roles("administrador")),
    db: Session = Depends(get_db),
):
    """Crea la cuenta (rol 'gestor') de la ficha y las vincula.

    Solo administradores. La contrasena inicial no se envia por correo:
    el admin la comparte con el gestor por otro canal.
    """
    del _administrador
    gestor = get_gestor_activo(db, id_gestor)
    if gestor.id_usuario is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El gestor ya tiene una cuenta asignada",
        )
    if get_usuario_by_correo(db, cuenta_data.correo_electronico) is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe un usuario registrado con este correo electrónico",
        )
    try:
        return crear_cuenta_de_gestor(db, gestor, cuenta_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pudo crear la cuenta del gestor",
        )


@router.get("", response_model=list[GestorVeterinariaResponse])
def list_active_gestores(
    _administrador: Usuario = Depends(require_roles("administrador")),
    db: Session = Depends(get_db),
):
    """Lista los gestores activos. Solo administradores."""
    del _administrador
    return get_gestores_activos(db)


@router.get("/veterinaria/{id_veterinaria}", response_model=list[GestorVeterinariaResponse])
def list_active_gestores_by_veterinaria(
    id_veterinaria: int,
    _administrador: Usuario = Depends(require_roles("administrador")),
    db: Session = Depends(get_db),
):
    """Lista los gestores activos de una veterinaria. Solo administradores."""
    del _administrador
    validar_veterinaria_activa(db, id_veterinaria)
    return get_gestores_activos_by_veterinaria(db, id_veterinaria)


@router.get("/{id_gestor}", response_model=GestorVeterinariaResponse)
def get_gestor_detail(
    id_gestor: int,
    _administrador: Usuario = Depends(require_roles("administrador")),
    db: Session = Depends(get_db),
):
    """Devuelve el detalle de un gestor activo. Solo administradores."""
    del _administrador
    return get_gestor_activo(db, id_gestor)


@router.patch("/{id_gestor}", response_model=GestorVeterinariaResponse)
def update_gestor_detail(
    id_gestor: int,
    gestor_data: GestorVeterinariaUpdate,
    _administrador: Usuario = Depends(require_roles("administrador")),
    db: Session = Depends(get_db),
):
    """Actualiza la ficha del gestor. Solo administradores."""
    del _administrador
    gestor = get_gestor_activo(db, id_gestor)
    if gestor_data.id_veterinaria is not None:
        validar_veterinaria_activa(db, gestor_data.id_veterinaria)
    try:
        return update_gestor(db, gestor, gestor_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pudo actualizar el gestor",
        )


@router.delete("/{id_gestor}", response_model=GestorVeterinariaResponse)
def deactivate_gestor_detail(
    id_gestor: int,
    _administrador: Usuario = Depends(require_roles("administrador")),
    db: Session = Depends(get_db),
):
    """Desactiva un gestor sin borrarlo fisicamente de la base de datos.

    Si tiene cuenta, la cuenta se desactiva tambien. Solo administradores.
    """
    del _administrador
    gestor = get_gestor_activo(db, id_gestor)
    return desactivar_gestor(db, gestor)
