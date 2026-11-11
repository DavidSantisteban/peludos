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
from app.models.carrito_compra import CarritoCompra
from app.models.usuario import Usuario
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


def create_user(email: str) -> tuple[Usuario, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Cliente Pedido",
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return usuario, token


def create_cart_context() -> tuple[str, int, int]:
    usuario, token = create_user("pedido@test.com")
    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Pedido",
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
            stock=8,
        ),
    )
    carrito = create_carrito(
        db, usuario.id_usuario, CarritoCompraCreate()
    )
    create_detalle(db, carrito.id_carrito, producto.id_producto, 2, Decimal("15.90"))
    ids = (token, carrito.id_carrito, veterinaria.id_veterinaria)
    db.close()
    return ids


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_crea_pedido_calculando_total_y_marca_carrito_comprado():
    reset_db()
    token, id_carrito, id_veterinaria = create_cart_context()

    response = client.post(
        "/pedidos",
        json={
            "id_carrito": id_carrito,
            "id_veterinaria": id_veterinaria,
            "metodo_pago": "tarjeta",
            "direccion_entrega": "Calle 10 #20-30",
        },
        headers=auth(token),
    )

    assert response.status_code == 201
    assert Decimal(response.json()["total"]) == Decimal("31.80")
    assert response.json()["estado_pedido"] == "pendiente"
    db = TestingSessionLocal()
    carrito = db.query(CarritoCompra).filter_by(id_carrito=id_carrito).one()
    assert carrito.estado == "comprado"
    db.close()


def test_no_puede_ver_pedido_ajeno_ni_crear_con_carrito_vacio():
    reset_db()
    token, id_carrito, id_veterinaria = create_cart_context()
    response = client.post(
        "/pedidos",
        json={
            "id_carrito": id_carrito,
            "id_veterinaria": id_veterinaria,
            "direccion_entrega": "Calle 10 #20-30",
        },
        headers=auth(token),
    )
    id_pedido = response.json()["id_pedido"]
    db = TestingSessionLocal()
    carrito_vacio = create_carrito(db, 1, CarritoCompraCreate())
    db.close()
    response = client.post(
        "/pedidos",
        json={
            "id_carrito": carrito_vacio.id_carrito,
            "id_veterinaria": id_veterinaria,
            "direccion_entrega": "Calle 10 #20-30",
        },
        headers=auth(token),
    )
    assert response.status_code == 400

    _, other_token = create_user("otro-pedido@test.com")
    assert (
        client.get(f"/pedidos/{id_pedido}", headers=auth(other_token)).status_code
        == 404
    )


def test_respuestas_incluyen_items_y_nombre_del_cliente():
    """Las tarjetas necesitan saber que compro y quien: items + cliente."""
    reset_db()
    token, id_carrito, id_veterinaria = create_cart_context()

    id_pedido = client.post(
        "/pedidos",
        json={
            "id_carrito": id_carrito,
            "id_veterinaria": id_veterinaria,
            "metodo_pago": "tarjeta",
            "direccion_entrega": "Calle 10 #20-30",
        },
        headers=auth(token),
    ).json()["id_pedido"]

    esperado = [
        {
            "id_producto": 1,
            "nombre_producto": "Alimento premium",
            "cantidad": 2,
            "precio_unitario": "15.90",
            "subtotal": "31.80",
        }
    ]

    detalle = client.get(f"/pedidos/{id_pedido}", headers=auth(token))
    assert detalle.status_code == 200
    cuerpo = detalle.json()
    assert cuerpo["cliente_nombre"] == "Cliente Pedido"
    assert cuerpo["items"] == esperado

    listado = client.get("/pedidos", headers=auth(token))
    assert listado.status_code == 200
    pedido_listado = next(
        p for p in listado.json() if p["id_pedido"] == id_pedido
    )
    assert pedido_listado["items"] == esperado
    assert pedido_listado["cliente_nombre"] == "Cliente Pedido"
