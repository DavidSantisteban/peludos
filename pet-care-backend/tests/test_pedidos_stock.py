from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.carrito_compra import create_carrito
from app.crud.detalle_carrito import create_detalle
from app.crud.producto import create_producto
from app.crud.usuario import create_usuario
from app.crud.veterinaria import create_veterinaria
from app.database import Base, get_db
from app.main import app
from app.models.pedido import Pedido
from app.models.producto import Producto
from app.schemas.carrito_compra import CarritoCompraCreate
from app.schemas.producto import ProductoCreate
from app.schemas.usuario import UsuarioCreate
from app.schemas.veterinaria import VeterinariaCreate


engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)
client = TestClient(app)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def set_db_override():
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def create_user(email: str, rol: str = "cliente") -> tuple[int, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo=email.split("@")[0],
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    usuario.rol = rol
    db.commit()
    db.refresh(usuario)
    id_usuario = usuario.id_usuario
    token = create_access_token({"sub": str(id_usuario)})
    db.close()
    return id_usuario, token


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def crear_vet_y_producto(stock: int = 8) -> tuple[int, int]:
    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Stock",
            direccion="Av. Principal 123",
            telefono="555123456",
        ),
    )
    producto = create_producto(
        db,
        ProductoCreate(
            id_veterinaria=veterinaria.id_veterinaria,
            nombre_producto="Alimento premium",
            precio_compra=Decimal("10.00"),
            precio_venta=Decimal("15.90"),
            stock=stock,
        ),
    )
    ids = (veterinaria.id_veterinaria, producto.id_producto)
    db.close()
    return ids


def crear_carrito_con_linea(
    id_usuario: int, id_producto: int, cantidad: int
) -> int:
    db = TestingSessionLocal()
    carrito = create_carrito(db, id_usuario, CarritoCompraCreate())
    create_detalle(
        db, carrito.id_carrito, id_producto, cantidad, Decimal("15.90")
    )
    id_carrito = carrito.id_carrito
    db.close()
    return id_carrito


def stock_actual(id_producto: int) -> int:
    db = TestingSessionLocal()
    valor = db.query(Producto).filter_by(id_producto=id_producto).one().stock
    db.close()
    return valor


def pedidos_existentes() -> int:
    db = TestingSessionLocal()
    total = db.query(Pedido).count()
    db.close()
    return total


def crear_gestor(email: str, id_veterinaria: int) -> str:
    """Cuenta con rol 'gestor' + ficha vinculada a la veterinaria.

    Desde F3 quien cancela y despacha es la clinica (su gestor), no el
    admin del sistema.
    """
    db = TestingSessionLocal()
    from app.crud.gestor_veterinaria import create_gestor
    from app.schemas.gestor_veterinaria import GestorVeterinariaCreate

    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo=email.split("@")[0],
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    usuario.rol = "gestor"
    db.flush()
    ficha = create_gestor(
        db,
        GestorVeterinariaCreate(
            id_veterinaria=id_veterinaria,
            nombre_completo="Rocio Encargada",
        ),
    )
    ficha.id_usuario = usuario.id_usuario
    db.commit()
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return token


def crear_pedido(token: str, id_carrito: int, id_veterinaria: int):
    return client.post(
        "/pedidos",
        json={
            "id_carrito": id_carrito,
            "id_veterinaria": id_veterinaria,
            "metodo_pago": "tarjeta",
            "direccion_entrega": "Calle 10 #20-30",
        },
        headers=auth(token),
    )


def test_crear_pedido_descuenta_stock():
    """Un pedido debe descontar las unidades pedidas del inventario."""
    reset_db()
    _, token_cliente = create_user("stock@test.com")
    id_vet, id_prod = crear_vet_y_producto(stock=8)
    id_carrito = crear_carrito_con_linea(1, id_prod, cantidad=3)

    response = crear_pedido(token_cliente, id_carrito, id_vet)

    assert response.status_code == 201
    assert stock_actual(id_prod) == 5
    db = TestingSessionLocal()
    assert Decimal(db.query(Pedido).one().total) == Decimal("47.70")
    db.close()


def test_pedido_rechaza_cantidades_totales_que_superan_el_stock():
    """Una linea con cantidad mayor al stock no debe poder convertirse en pedido."""
    reset_db()
    _, token_cliente = create_user("stock2@test.com")
    id_vet, id_prod = crear_vet_y_producto(stock=8)
    id_carrito = crear_carrito_con_linea(1, id_prod, cantidad=9)

    response = crear_pedido(token_cliente, id_carrito, id_vet)

    assert response.status_code == 400
    assert stock_actual(id_prod) == 8
    assert pedidos_existentes() == 0
    # El carrito sigue activo: la transaccion llego a rollback.
    carrito = client.get(f"/carritos/{id_carrito}", headers=auth(token_cliente))
    assert carrito.json()["estado"] == "activo"


def test_agregar_mismo_producto_fusiona_lineas_y_respeta_stock():
    """El mismo producto ocupa una sola linea y no supera el stock acumulado."""
    reset_db()
    _, token_cliente = create_user("fusion@test.com")
    id_vet, id_prod = crear_vet_y_producto(stock=5)
    id_carrito = client.post("/carritos", json={}, headers=auth(token_cliente)).json()[
        "id_carrito"
    ]

    primera = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_prod, "cantidad": 3},
        headers=auth(token_cliente),
    )
    assert primera.status_code == 201

    exceso = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_prod, "cantidad": 3},
        headers=auth(token_cliente),
    )
    assert exceso.status_code == 400

    ajustado = client.patch(
        f"/carritos/{id_carrito}/detalles/{primera.json()['id_detalle_carrito']}",
        json={"cantidad": 3},
        headers=auth(token_cliente),
    )
    assert ajustado.status_code == 200

    hasta_stock = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_prod, "cantidad": 2},
        headers=auth(token_cliente),
    )
    assert hasta_stock.status_code == 200

    detalles = client.get(
        f"/carritos/{id_carrito}/detalles", headers=auth(token_cliente)
    ).json()
    assert len(detalles) == 1
    assert detalles[0]["cantidad"] == 5
    assert Decimal(detalles[0]["subtotal"]) == Decimal("79.50")


def test_cancelar_pedido_repone_el_stock():
    """Cancelar un pedido devuelve las unidades al inventario."""
    reset_db()
    _, token_cliente = create_user("cancel@test.com")
    id_vet, id_prod = crear_vet_y_producto(stock=5)
    token_gestor = crear_gestor("gestor-stock@test.com", id_vet)
    id_carrito = crear_carrito_con_linea(1, id_prod, cantidad=3)

    id_pedido = crear_pedido(token_cliente, id_carrito, id_vet).json()["id_pedido"]
    assert stock_actual(id_prod) == 2

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "cancelado"},
        headers=auth(token_gestor),
    )
    assert response.status_code == 200
    assert response.json()["estado_pedido"] == "cancelado"
    assert stock_actual(id_prod) == 5


def test_transiciones_de_estado_del_pedido():
    """El estado avanza solo hacia adelante; entregado es final."""
    reset_db()
    _, token_cliente = create_user("flujo@test.com")
    id_vet, _ = crear_vet_y_producto(stock=8)
    token_gestor = crear_gestor("gestor-flujo@test.com", id_vet)
    id_carrito = crear_carrito_con_linea(1, 1, cantidad=2)
    id_pedido = crear_pedido(token_cliente, id_carrito, id_vet).json()["id_pedido"]

    def cambiar(estado: str, token: str = None):
        return client.patch(
            f"/pedidos/{id_pedido}/estado",
            json={"estado_pedido": estado},
            headers=auth(token or token_gestor),
        )

    assert cambiar("entregado").status_code == 400
    assert cambiar("procesando").status_code == 400
    assert cambiar("enviado").status_code == 400

    # la clinica despacha hasta enviado
    for estado in ("confirmado", "procesando", "enviado"):
        response = cambiar(estado)
        assert response.status_code == 200, response.json()
        assert response.json()["estado_pedido"] == estado

    # el gestor no marca la entrega: la confirma quien la recibio
    assert cambiar("entregado").status_code == 400
    response = cambiar("entregado", token_cliente)
    assert response.status_code == 200, response.json()
    assert response.json()["estado_pedido"] == "entregado"
    assert response.json()["fecha_entrega"] is not None

    assert cambiar("cancelado").status_code == 400


def test_checkout_recalcula_total_con_precio_vigente_del_catalogo():
    reset_db()
    _, token_cliente = create_user("precio-checkout@test.com")
    id_vet, id_prod = crear_vet_y_producto(stock=8)
    id_carrito = crear_carrito_con_linea(1, id_prod, cantidad=2)

    # La clinica sube el precio de 15.90 a 25.00 antes del checkout
    db = TestingSessionLocal()
    prod = db.query(Producto).filter_by(id_producto=id_prod).one()
    prod.precio_venta = Decimal("25.00")
    db.commit()
    db.close()

    response = crear_pedido(token_cliente, id_carrito, id_vet)
    assert response.status_code == 201
    data = response.json()
    assert Decimal(data["total"]) == Decimal("50.00")
    assert Decimal(data["items"][0]["precio_unitario"]) == Decimal("25.00")
    assert Decimal(data["items"][0]["subtotal"]) == Decimal("50.00")


def test_cancelado_no_acepta_nuevas_transiciones():
    reset_db()
    _, token_cliente = create_user("cancel2@test.com")
    id_vet, _ = crear_vet_y_producto(stock=8)
    token_gestor = crear_gestor("gestor-cancel2@test.com", id_vet)
    id_carrito = crear_carrito_con_linea(1, 1, cantidad=2)
    id_pedido = crear_pedido(token_cliente, id_carrito, id_vet).json()["id_pedido"]

    cancelado = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "cancelado"},
        headers=auth(token_gestor),
    )
    assert cancelado.status_code == 200
    assert (
        client.patch(
            f"/pedidos/{id_pedido}/estado",
            json={"estado_pedido": "pendiente"},
            headers=auth(token_gestor),
        ).status_code
        == 400
    )
