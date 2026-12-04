from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.crud.detalle_carrito import get_detalles_by_carrito
from app.crud.pedido import (
    get_pedido_by_id,
    get_pedidos_by_usuario,
    get_pedidos_by_veterinaria,
    get_pedidos_todos,
    update_pedido,
)
from app.crud.producto import get_producto_by_id
from app.crud.profesional import get_profesional_by_id_usuario
from app.crud.gestor_veterinaria import get_gestor_by_id_usuario
from app.crud.veterinaria import get_veterinaria_by_id
from app.database import get_db
from app.models.carrito_compra import CarritoCompra
from app.models.detalle_carrito import DetalleCarrito
from app.models.pedido import Pedido
from app.models.producto import Producto
from app.models.usuario import Usuario
from app.schemas.pedido import (
    PedidoClienteUpdate,
    PedidoCreate,
    PedidoEstadoUpdate,
    PedidoResponse,
)

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])

# Cliente sobre su propio pedido: cancelar mientras la veterinaria aun no
# lo prepara, y confirmar la recepcion cuando llega. Quien recibe el
# paquete cierra el ciclo, no quien despacha.
TRANSICIONES_CLIENTE = {
    "pendiente": {"cancelado"},
    "confirmado": {"cancelado"},
    "enviado": {"entregado"},
}

# Profesional despacha: todo el ciclo de su veterinaria hasta 'enviado'.
# No marca la entrega: esa la confirma el cliente que recibio el paquete.
# El gestor (recepcion de la clinica) despacha con las mismas reglas.
TRANSICIONES_PROFESIONAL = {
    "pendiente": {"confirmado", "cancelado"},
    "confirmado": {"procesando", "cancelado"},
    "procesando": {"enviado"},
    "enviado": set(),
    "entregado": set(),
    "cancelado": set(),
}


def get_pedido_del_usuario(db: Session, id_pedido: int, id_usuario: int) -> Pedido:
    pedido = get_pedido_by_id(db, id_pedido)
    if pedido is None or pedido.id_usuario != id_usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pedido no encontrado"
        )
    return pedido


def detallar_pedidos(db: Session, pedidos: list[Pedido]) -> list[dict]:
    """Completa cada pedido con sus lineas y el nombre de quien compro.

    Los items viven en detalle_carrito (via id_carrito) y el nombre en
    usuarios (via id_usuario): dos consultas en lote para no caer en N+1
    en los listados.
    """
    if not pedidos:
        return []
    filas = (
        db.query(DetalleCarrito, Producto)
        .join(Producto, Producto.id_producto == DetalleCarrito.id_producto)
        .filter(DetalleCarrito.id_carrito.in_([p.id_carrito for p in pedidos]))
        .order_by(DetalleCarrito.id_detalle_carrito)
        .all()
    )
    usuarios = (
        db.query(Usuario)
        .filter(Usuario.id_usuario.in_([p.id_usuario for p in pedidos]))
        .all()
    )
    nombres = {u.id_usuario: u.nombre_completo for u in usuarios}
    items_por_carrito: dict[int, list[dict]] = {}
    for detalle, producto in filas:
        items_por_carrito.setdefault(detalle.id_carrito, []).append(
            {
                "id_producto": detalle.id_producto,
                "nombre_producto": producto.nombre_producto,
                "cantidad": detalle.cantidad,
                "precio_unitario": detalle.precio_unitario,
                "subtotal": detalle.subtotal,
            }
        )
    respuestas = []
    for pedido in pedidos:
        datos = PedidoResponse.model_validate(pedido).model_dump(mode="python")
        datos["items"] = items_por_carrito.get(pedido.id_carrito, [])
        datos["cliente_nombre"] = nombres.get(pedido.id_usuario)
        respuestas.append(datos)
    return respuestas


def validar_carrito_para_pedido(
    db: Session, carrito_id: int, id_usuario: int
) -> tuple:
    """Valida propiedad, estado activo, contenido y veterinaria del carrito.

    Devuelve (carrito, detalles).
    """
    carrito = (
        db.query(CarritoCompra)
        .filter(CarritoCompra.id_carrito == carrito_id)
        .with_for_update()
        .first()
    )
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
    return carrito, detalles


def validar_productos_del_carrito(
    db: Session, detalles: list, id_veterinaria: int
) -> dict:
    """Agrupa las cantidades por producto y valida producto y veterinaria.

    Devuelve {"total": Decimal, "lineas": {id_producto: registro}}.
    """
    cantidades: dict[int, int] = {}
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
        cantidades[detalle.id_producto] = (
            cantidades.get(detalle.id_producto, 0) + detalle.cantidad
        )

    productos = (
        db.query(Producto)
        .filter(Producto.id_producto.in_(sorted(cantidades.keys())))
        .order_by(Producto.id_producto)
        .with_for_update()
        .all()
    )
    productos_por_id = {p.id_producto: p for p in productos}
    total = Decimal("0.00")
    resultado: dict = {}
    for detalle in detalles:
        producto = productos_por_id[detalle.id_producto]
        detalle.precio_unitario = producto.precio_venta
        detalle.subtotal = producto.precio_venta * detalle.cantidad
        resultado.setdefault(
            detalle.id_producto,
            {
                "producto": producto,
                "cantidad": 0,
                "subtotal": Decimal("0.00"),
            },
        )
        entrada = resultado[detalle.id_producto]
        entrada["cantidad"] += detalle.cantidad
        entrada["subtotal"] += detalle.subtotal
        total += detalle.subtotal

    # Validacion de stock contra las cantidades totales por producto.
    for entrada in resultado.values():
        producto: Producto = entrada["producto"]
        if producto.stock < entrada["cantidad"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"El stock del producto '{producto.nombre_producto}' es "
                    f"insuficiente para la cantidad solicitada"
                ),
            )
    return {"total": total, "lineas": resultado}


@router.post("", response_model=PedidoResponse, status_code=status.HTTP_201_CREATED)
def create_my_pedido(
    pedido_data: PedidoCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea el pedido descontando stock en una sola transaccion."""
    veterinaria = get_veterinaria_by_id(db, pedido_data.id_veterinaria)
    if veterinaria is None or not veterinaria.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La veterinaria indicada no existe o no está activa",
        )

    carrito, detalles = validar_carrito_para_pedido(
        db, pedido_data.id_carrito, usuario_actual.id_usuario
    )
    calculo = validar_productos_del_carrito(
        db, detalles, pedido_data.id_veterinaria
    )

    pedido = Pedido(
        id_usuario=usuario_actual.id_usuario,
        id_veterinaria=pedido_data.id_veterinaria,
        id_carrito=carrito.id_carrito,
        total=calculo["total"],
        metodo_pago=pedido_data.metodo_pago,
        direccion_entrega=pedido_data.direccion_entrega,
        notas=pedido_data.notas,
    )
    db.add(pedido)
    # Descuento de stock y cierre del carrito en el mismo commit que el pedido.
    # Ante cualquier fallo, rollback deja stock, carrito y pedido consistentes.
    for entrada in calculo["lineas"].values():
        producto: Producto = entrada["producto"]
        producto.stock -= entrada["cantidad"]
    carrito.estado = "comprado"
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El carrito ya fue utilizado para crear un pedido",
        )
    db.refresh(pedido)
    return detallar_pedidos(db, [pedido])[0]


@router.get("", response_model=list[PedidoResponse])
def list_my_pedidos(
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return detallar_pedidos(db, get_pedidos_by_usuario(db, usuario_actual.id_usuario))


@router.get("/todos", response_model=list[PedidoResponse])
def list_todos_pedidos(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    _administrador: Usuario = Depends(require_roles("administrador")),
    db: Session = Depends(get_db),
):
    """Listado global de pedidos. Solo administradores (supervision)."""
    del _administrador
    return detallar_pedidos(db, get_pedidos_todos(db, skip=skip, limit=limit))


@router.get("/mi-veterinaria", response_model=list[PedidoResponse])
def list_pedidos_mi_veterinaria(
    usuario_actual: Usuario = Depends(require_roles("profesional", "gestor")),
    db: Session = Depends(get_db),
):
    """Pedidos de la veterinaria del autenticado, para despacharlos.

    Profesional: via su ficha. Gestor: via su ficha (es la recepcion de
    la clinica). Error 404 si la cuenta no tiene ficha vinculada.
    """
    if usuario_actual.rol == "gestor":
        ficha = get_gestor_by_id_usuario(db, usuario_actual.id_usuario)
        if ficha is None or not ficha.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="El usuario autenticado no tiene una ficha de gestor",
            )
        id_veterinaria = ficha.id_veterinaria
    else:
        profesional = get_profesional_by_id_usuario(db, usuario_actual.id_usuario)
        if profesional is None or not profesional.activo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="El usuario autenticado no tiene una ficha de profesional",
            )
        id_veterinaria = profesional.id_veterinaria
    veterinaria = get_veterinaria_by_id(db, id_veterinaria)
    if veterinaria is None or not veterinaria.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La veterinaria asociada no está activa",
        )
    return detallar_pedidos(db, get_pedidos_by_veterinaria(db, id_veterinaria))


@router.get("/{id_pedido}", response_model=PedidoResponse)
def get_my_pedido(
    id_pedido: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pedido = get_pedido_del_usuario(db, id_pedido, usuario_actual.id_usuario)
    return detallar_pedidos(db, [pedido])[0]


@router.patch("/{id_pedido}", response_model=PedidoResponse)
def update_my_pedido(
    id_pedido: int,
    pedido_data: PedidoClienteUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """El cliente solo edita metodo de pago, direccion y notas.

    Solo mientras el pedido sigue pendiente.
    """
    pedido = get_pedido_del_usuario(db, id_pedido, usuario_actual.id_usuario)
    if pedido.estado_pedido != "pendiente":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El pedido ya fue confirmado y no se puede editar",
        )
    return detallar_pedidos(db, [update_pedido(db, pedido, pedido_data)])[0]


def reponer_stock_de_pedido(db: Session, pedido: Pedido) -> None:
    """Devuelve al inventario las cantidades del carrito del pedido cancelado."""
    detalles = get_detalles_by_carrito(db, pedido.id_carrito)
    if not detalles:
        return
    ids_producto = sorted({d.id_producto for d in detalles})
    productos = (
        db.query(Producto)
        .filter(Producto.id_producto.in_(ids_producto))
        .order_by(Producto.id_producto)
        .with_for_update()
        .all()
    )
    productos_por_id = {p.id_producto: p for p in productos}
    for detalle in detalles:
        producto = productos_por_id.get(detalle.id_producto)
        if producto is not None:
            producto.stock += detalle.cantidad


@router.patch("/{id_pedido}/estado", response_model=PedidoResponse)
def update_pedido_estado(
    id_pedido: int,
    estado_data: PedidoEstadoUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cambia el estado de un pedido segun el rol de quien lo pide.

    Reglas:
    - Cliente: sobre su propio pedido puede cancelarlo mientras la
      veterinaria aun no lo prepara (pendiente/confirmado) y confirmar la
      recepcion cuando llega (enviado -> entregado). Si ya esta en
      preparacion o despues, no puede.
    - Profesional: despacha el pedido de su veterinaria hasta 'enviado';
      no marca la entrega.
    - Gestor: despacha con las mismas reglas del profesional para los
      pedidos de su veterinaria (es la recepcion de la clinica).
    El administrador del sistema no despacha: ve con GET /pedidos/todos.
    """
    pedido = (
        db.query(Pedido)
        .filter(Pedido.id_pedido == id_pedido)
        .with_for_update()
        .first()
    )
    if pedido is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pedido no encontrado"
        )
    rol = usuario_actual.rol
    if rol == "cliente":
        # mismo criterio que los demas endpoints del cliente: si el pedido
        # no es suyo, no existe para el
        if pedido.id_usuario != usuario_actual.id_usuario:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Pedido no encontrado"
            )
        permitidos = TRANSICIONES_CLIENTE.get(pedido.estado_pedido, set())
    elif rol == "profesional":
        profesional = get_profesional_by_id_usuario(db, usuario_actual.id_usuario)
        veterinaria = (
            get_veterinaria_by_id(db, profesional.id_veterinaria)
            if profesional is not None
            else None
        )
        if (
            profesional is None
            or not profesional.activo
            or veterinaria is None
            or not veterinaria.activo
            or profesional.id_veterinaria != pedido.id_veterinaria
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo el personal de la veterinaria del pedido puede cambiar su estado",
            )
        permitidos = TRANSICIONES_PROFESIONAL[pedido.estado_pedido]
    elif rol == "gestor":
        ficha = get_gestor_by_id_usuario(db, usuario_actual.id_usuario)
        veterinaria = (
            get_veterinaria_by_id(db, ficha.id_veterinaria)
            if ficha is not None
            else None
        )
        if (
            ficha is None
            or not ficha.activo
            or veterinaria is None
            or not veterinaria.activo
            or ficha.id_veterinaria != pedido.id_veterinaria
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo el personal de la veterinaria del pedido puede cambiar su estado",
            )
        permitidos = TRANSICIONES_PROFESIONAL[pedido.estado_pedido]
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Rol sin permisos para cambiar el estado de pedidos",
        )
    nuevo = estado_data.estado_pedido
    if nuevo not in permitidos:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"No se puede pasar de '{pedido.estado_pedido}' a '{nuevo}'. "
                f"Transiciones permitidas: {', '.join(sorted(permitidos)) or 'ninguna'}"
            ),
        )
    if nuevo == "cancelado":
        reponer_stock_de_pedido(db, pedido)
    if nuevo == "entregado":
        pedido.fecha_entrega = datetime.now(timezone.utc)
    pedido.estado_pedido = nuevo
    db.commit()
    db.refresh(pedido)
    return detallar_pedidos(db, [pedido])[0]
