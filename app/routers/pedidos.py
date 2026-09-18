from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.crud.carrito_compra import get_carrito_by_id
from app.crud.detalle_carrito import get_detalles_by_carrito
from app.crud.pedido import (
    create_pedido,
    get_pedido_by_id,
    get_pedidos_by_usuario,
    update_pedido,
)
from app.crud.producto import get_producto_by_id
from app.crud.veterinaria import get_veterinaria_by_id
from app.database import get_db
from app.models.pedido import Pedido
from app.models.usuario import Usuario
from app.schemas.pedido import PedidoCreate, PedidoResponse, PedidoUpdate

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])


def get_pedido_del_usuario(db: Session, id_pedido: int, id_usuario: int) -> Pedido:
    pedido = get_pedido_by_id(db, id_pedido)
    if pedido is None or pedido.id_usuario != id_usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pedido no encontrado"
        )
    return pedido


def calcular_total_y_validar_carrito(
    db: Session, carrito_id: int, id_usuario: int, id_veterinaria: int
) -> Decimal:
    carrito = get_carrito_by_id(db, carrito_id)
    if carrito is None or carrito.id_usuario != id_usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Carrito no encontrado"
        )
    if carrito.estado != "activo":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El carrito no está disponible para crear un pedido",
        )

    detalles = get_detalles_by_carrito(db, carrito_id)
    if not detalles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede crear un pedido con un carrito vacío",
        )

    veterinaria = get_veterinaria_by_id(db, id_veterinaria)
    if veterinaria is None or not veterinaria.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La veterinaria indicada no existe o no está activa",
        )

    total = Decimal("0.00")
    for detalle in detalles:
        producto = get_producto_by_id(db, detalle.id_producto)
        if (
            producto is None
            or not producto.activo
            or producto.id_veterinaria != id_veterinaria
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Todos los productos del carrito deben pertenecer a la veterinaria indicada",
            )
        total += detalle.subtotal
    return total


@router.post("", response_model=PedidoResponse, status_code=status.HTTP_201_CREATED)
def create_my_pedido(
    pedido_data: PedidoCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total = calcular_total_y_validar_carrito(
        db,
        pedido_data.id_carrito,
        usuario_actual.id_usuario,
        pedido_data.id_veterinaria,
    )
    pedido = create_pedido(
        db,
        usuario_actual.id_usuario,
        pedido_data.id_veterinaria,
        pedido_data.id_carrito,
        total,
        pedido_data.metodo_pago,
        pedido_data.direccion_entrega,
        pedido_data.notas,
    )
    carrito = get_carrito_by_id(db, pedido_data.id_carrito)
    carrito.estado = "comprado"
    db.commit()
    return pedido


@router.get("", response_model=list[PedidoResponse])
def list_my_pedidos(
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_pedidos_by_usuario(db, usuario_actual.id_usuario)


@router.get("/{id_pedido}", response_model=PedidoResponse)
def get_my_pedido(
    id_pedido: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_pedido_del_usuario(db, id_pedido, usuario_actual.id_usuario)


@router.patch("/{id_pedido}", response_model=PedidoResponse)
def update_my_pedido(
    id_pedido: int,
    pedido_data: PedidoUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pedido = get_pedido_del_usuario(db, id_pedido, usuario_actual.id_usuario)
    return update_pedido(db, pedido, pedido_data)
