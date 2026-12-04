from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.crud.gestor_veterinaria import get_gestor_by_id_usuario
from app.crud.producto import (
    create_producto,
    desactivar_producto,
    get_productos_activos,
    get_productos_activos_by_veterinaria,
    update_producto,
)
from app.crud.veterinaria import get_veterinaria_by_id
from app.database import get_db
from app.models.producto import Producto
from app.models.usuario import Usuario
from app.models.veterinaria import Veterinaria
from app.schemas.producto import (
    ProductoCreate,
    ProductoPublicoResponse,
    ProductoResponse,
    ProductoUpdate,
)

router = APIRouter(prefix="/productos", tags=["Productos"])


def get_ficha_gestor_autenticada(db: Session, usuario_actual: Usuario):
    """La ficha del gestor autenticado; 404 si su cuenta no tiene ficha."""
    ficha = get_gestor_by_id_usuario(db, usuario_actual.id_usuario)
    if ficha is None or not ficha.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El usuario autenticado no tiene una ficha de gestor",
        )
    return ficha


def get_producto_activo(db: Session, id_producto: int) -> Producto:
    """Producto visible solo si esta activo y su veterinaria tambien."""
    producto = (
        db.query(Producto)
        .join(Veterinaria, Veterinaria.id_veterinaria == Producto.id_veterinaria)
        .filter(
            Producto.id_producto == id_producto,
            Producto.activo.is_(True),
            Veterinaria.activo.is_(True),
        )
        .first()
    )
    if producto is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado"
        )
    return producto


def validar_veterinaria_activa(db: Session, id_veterinaria: int) -> None:
    veterinaria = get_veterinaria_by_id(db, id_veterinaria)
    if veterinaria is None or not veterinaria.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La veterinaria indicada no existe o no está activa",
        )


@router.post("", response_model=ProductoResponse, status_code=status.HTTP_201_CREATED)
def create_producto_for_current_user(
    producto_data: ProductoCreate,
    usuario_actual: Usuario = Depends(require_roles("gestor")),
    db: Session = Depends(get_db),
):
    """Sube un producto al catalogo de la veterinaria del gestor.

    El catalogo lo maneja cada clinica (su gestor), no el admin del
    sistema: el payload debe apuntar a la veterinaria de la ficha.
    """
    ficha = get_ficha_gestor_autenticada(db, usuario_actual)
    if producto_data.id_veterinaria != ficha.id_veterinaria:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo puedes publicar productos en tu veterinaria",
        )
    validar_veterinaria_activa(db, producto_data.id_veterinaria)
    return create_producto(db, producto_data)


@router.get("", response_model=list[ProductoPublicoResponse])
def list_active_productos(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    del usuario_actual
    return get_productos_activos(db, skip=skip, limit=limit)


@router.get("/mi-veterinaria", response_model=list[ProductoResponse])
def list_my_veterinaria_productos(
    usuario_actual: Usuario = Depends(require_roles("gestor")),
    db: Session = Depends(get_db),
):
    """Catálogo completo de la veterinaria del gestor (incluye precio_compra)."""
    ficha = get_ficha_gestor_autenticada(db, usuario_actual)
    return get_productos_activos_by_veterinaria(db, ficha.id_veterinaria)


@router.get("/{id_producto}", response_model=ProductoPublicoResponse)
def get_producto_detail(
    id_producto: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    del usuario_actual
    return get_producto_activo(db, id_producto)


@router.patch("/{id_producto}", response_model=ProductoResponse)
def update_producto_detail(
    id_producto: int,
    producto_data: ProductoUpdate,
    usuario_actual: Usuario = Depends(require_roles("gestor")),
    db: Session = Depends(get_db),
):
    ficha = get_ficha_gestor_autenticada(db, usuario_actual)
    producto = get_producto_activo(db, id_producto)
    if producto.id_veterinaria != ficha.id_veterinaria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado"
        )
    datos = producto_data.model_dump(exclude_unset=True)
    if datos.get("id_veterinaria") is not None and datos["id_veterinaria"] != ficha.id_veterinaria:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes mover el producto a otra veterinaria",
        )
    return update_producto(db, producto, producto_data)


@router.delete("/{id_producto}", response_model=ProductoResponse)
def deactivate_producto_detail(
    id_producto: int,
    usuario_actual: Usuario = Depends(require_roles("gestor")),
    db: Session = Depends(get_db),
):
    ficha = get_ficha_gestor_autenticada(db, usuario_actual)
    producto = get_producto_activo(db, id_producto)
    if producto.id_veterinaria != ficha.id_veterinaria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado"
        )
    return desactivar_producto(db, producto)
