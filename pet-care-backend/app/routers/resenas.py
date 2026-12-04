from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.crud.pedido import get_pedido_by_id
from app.crud.resena import (
    create_resena,
    desactivar_resena,
    get_resena_by_id,
    get_resenas_activas_by_veterinaria,
    update_resena,
)
from app.crud.veterinaria import get_veterinaria_by_id
from app.database import get_db
from app.models.resena import Resena
from app.models.usuario import Usuario
from app.schemas.resena import ResenaCreate, ResenaResponse, ResenaUpdate

router = APIRouter(prefix="/resenas", tags=["Reseñas"])


def get_resena_del_usuario(db: Session, id_resena: int, id_usuario: int) -> Resena:
    resena = get_resena_by_id(db, id_resena)
    if resena is None or not resena.activo or resena.id_usuario != id_usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Reseña no encontrada"
        )
    return resena


def validar_veterinaria_activa(db: Session, id_veterinaria: int) -> None:
    veterinaria = get_veterinaria_by_id(db, id_veterinaria)
    if veterinaria is None or not veterinaria.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La veterinaria indicada no existe o no está activa",
        )


def validar_pedido_de_usuario(
    db: Session, id_pedido: int, id_usuario: int, id_veterinaria: int
) -> None:
    pedido = get_pedido_by_id(db, id_pedido)
    if (
        pedido is None
        or pedido.id_usuario != id_usuario
        or pedido.id_veterinaria != id_veterinaria
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El pedido no pertenece al usuario o a la veterinaria indicada",
        )
    if pedido.estado_pedido != "entregado":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo puedes reseñar pedidos entregados",
        )


def validar_primera_resena_de_pedido(
    db: Session, id_usuario: int, id_pedido: int
) -> None:
    """Una sola reseña activa por (usuario, pedido).

    El mismo criterio del índice parcial uq_resena_activa_por_pedido del
    modelo: si la reseña anterior se desactivó, el pedido puede reseñarse
    de nuevo. El índice en la base queda como red de seguridad.
    """
    existe = (
        db.query(Resena)
        .filter(
            Resena.id_usuario == id_usuario,
            Resena.id_pedido == id_pedido,
            Resena.activo.is_(True),
        )
        .first()
    )
    if existe is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya enviaste una reseña para este pedido",
        )


@router.post("", response_model=ResenaResponse, status_code=status.HTTP_201_CREATED)
def create_my_resena(
    resena_data: ResenaCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    validar_veterinaria_activa(db, resena_data.id_veterinaria)
    if resena_data.id_pedido is not None:
        validar_pedido_de_usuario(
            db,
            resena_data.id_pedido,
            usuario_actual.id_usuario,
            resena_data.id_veterinaria,
        )
        validar_primera_resena_de_pedido(
            db, usuario_actual.id_usuario, resena_data.id_pedido
        )
    return create_resena(db, usuario_actual.id_usuario, resena_data)


@router.get("/veterinaria/{id_veterinaria}", response_model=list[ResenaResponse])
def list_resenas_by_veterinaria(
    id_veterinaria: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    del usuario_actual
    validar_veterinaria_activa(db, id_veterinaria)
    return get_resenas_activas_by_veterinaria(db, id_veterinaria)


@router.patch("/{id_resena}", response_model=ResenaResponse)
def update_my_resena(
    id_resena: int,
    resena_data: ResenaUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resena = get_resena_del_usuario(db, id_resena, usuario_actual.id_usuario)
    return update_resena(db, resena, resena_data)


@router.delete("/{id_resena}", response_model=ResenaResponse)
def deactivate_my_resena(
    id_resena: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resena = get_resena_del_usuario(db, id_resena, usuario_actual.id_usuario)
    return desactivar_resena(db, resena)
