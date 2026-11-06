from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.crud.producto import (
    create_producto,
    desactivar_producto,
    get_productos_activos,
    update_producto,
)
from app.crud.veterinaria import get_veterinaria_by_id
from app.database import get_db
from app.models.producto import Producto
from app.models.usuario import Usuario
from app.models.veterinaria import Veterinaria
from app.schemas.producto import ProductoCreate, ProductoResponse, ProductoUpdate

router = APIRouter(prefix="/productos", tags=["Productos"])
ROLES_GESTION_PRODUCTOS = ("administrador",)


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
    usuario_actual: Usuario = Depends(require_roles(*ROLES_GESTION_PRODUCTOS)),
    db: Session = Depends(get_db),
):
    del usuario_actual
    validar_veterinaria_activa(db, producto_data.id_veterinaria)
    return create_producto(db, producto_data)


@router.get("", response_model=list[ProductoResponse])
def list_active_productos(
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    del usuario_actual
    return get_productos_activos(db)


@router.get("/{id_producto}", response_model=ProductoResponse)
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
    usuario_actual: Usuario = Depends(require_roles(*ROLES_GESTION_PRODUCTOS)),
    db: Session = Depends(get_db),
):
    del usuario_actual
    producto = get_producto_activo(db, id_producto)
    datos = producto_data.model_dump(exclude_unset=True)
    if "id_veterinaria" in datos:
        validar_veterinaria_activa(db, datos["id_veterinaria"])
    return update_producto(db, producto, producto_data)


@router.delete("/{id_producto}", response_model=ProductoResponse)
def deactivate_producto_detail(
    id_producto: int,
    usuario_actual: Usuario = Depends(require_roles(*ROLES_GESTION_PRODUCTOS)),
    db: Session = Depends(get_db),
):
    del usuario_actual
    return desactivar_producto(db, get_producto_activo(db, id_producto))
