from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.crud.carrito_compra import (
    create_carrito,
    get_carrito_by_id,
    get_carritos_by_usuario,
    update_carrito,
)
from app.crud.detalle_carrito import (
    create_detalle,
    delete_detalle,
    get_detalle_by_id,
    get_detalles_by_carrito,
    update_detalle,
)
from app.crud.producto import get_producto_by_id
from app.database import get_db
from app.models.carrito_compra import CarritoCompra
from app.models.detalle_carrito import DetalleCarrito
from app.models.usuario import Usuario
from app.schemas.carrito_compra import (
    CarritoCompraCreate,
    CarritoCompraResponse,
    CarritoCompraUpdate,
)
from app.schemas.detalle_carrito import (
    DetalleCarritoCreate,
    DetalleCarritoResponse,
    DetalleCarritoUpdate,
)

router = APIRouter(prefix="/carritos", tags=["Carritos de compras"])


def get_carrito_del_usuario(
    db: Session, id_carrito: int, id_usuario: int
) -> CarritoCompra:
    carrito = get_carrito_by_id(db, id_carrito)
    if carrito is None or carrito.id_usuario != id_usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Carrito no encontrado"
        )
    return carrito


def get_detalle_del_carrito(
    db: Session, id_carrito: int, id_detalle_carrito: int
) -> DetalleCarrito:
    detalle = get_detalle_by_id(db, id_detalle_carrito)
    if detalle is None or detalle.id_carrito != id_carrito:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Detalle no encontrado"
        )
    return detalle


def validar_producto_disponible(
    db: Session, id_producto: int, cantidad: int
):
    producto = get_producto_by_id(db, id_producto)
    if producto is None or not producto.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El producto indicado no existe o no está activo",
        )
    if producto.stock < cantidad:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La cantidad solicitada supera el stock disponible",
        )
    return producto


@router.post("", response_model=CarritoCompraResponse, status_code=status.HTTP_201_CREATED)
def create_my_carrito(
    carrito_data: CarritoCompraCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_carrito(db, usuario_actual.id_usuario, carrito_data)


@router.get("", response_model=list[CarritoCompraResponse])
def list_my_carritos(
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_carritos_by_usuario(db, usuario_actual.id_usuario)


@router.get("/{id_carrito}", response_model=CarritoCompraResponse)
def get_my_carrito(
    id_carrito: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_carrito_del_usuario(db, id_carrito, usuario_actual.id_usuario)


@router.patch("/{id_carrito}", response_model=CarritoCompraResponse)
def update_my_carrito(
    id_carrito: int,
    carrito_data: CarritoCompraUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    carrito = get_carrito_del_usuario(db, id_carrito, usuario_actual.id_usuario)
    return update_carrito(db, carrito, carrito_data)


@router.post(
    "/{id_carrito}/detalles",
    response_model=DetalleCarritoResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_detail_to_my_carrito(
    id_carrito: int,
    detalle_data: DetalleCarritoCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    carrito = get_carrito_del_usuario(db, id_carrito, usuario_actual.id_usuario)
    producto = validar_producto_disponible(
        db, detalle_data.id_producto, detalle_data.cantidad
    )
    return create_detalle(
        db,
        carrito.id_carrito,
        producto.id_producto,
        detalle_data.cantidad,
        producto.precio_venta,
    )


@router.get("/{id_carrito}/detalles", response_model=list[DetalleCarritoResponse])
def list_my_carrito_details(
    id_carrito: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    carrito = get_carrito_del_usuario(db, id_carrito, usuario_actual.id_usuario)
    return get_detalles_by_carrito(db, carrito.id_carrito)


@router.patch(
    "/{id_carrito}/detalles/{id_detalle_carrito}",
    response_model=DetalleCarritoResponse,
)
def update_my_carrito_detail(
    id_carrito: int,
    id_detalle_carrito: int,
    detalle_data: DetalleCarritoUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    carrito = get_carrito_del_usuario(db, id_carrito, usuario_actual.id_usuario)
    detalle = get_detalle_del_carrito(db, carrito.id_carrito, id_detalle_carrito)
    validar_producto_disponible(db, detalle.id_producto, detalle_data.cantidad)
    return update_detalle(db, detalle, detalle_data)


@router.delete(
    "/{id_carrito}/detalles/{id_detalle_carrito}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_my_carrito_detail(
    id_carrito: int,
    id_detalle_carrito: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    carrito = get_carrito_del_usuario(db, id_carrito, usuario_actual.id_usuario)
    detalle = get_detalle_del_carrito(db, carrito.id_carrito, id_detalle_carrito)
    delete_detalle(db, detalle)
