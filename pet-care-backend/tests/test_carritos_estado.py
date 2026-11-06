from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.carrito_compra import create_carrito
from app.crud.producto import create_producto
from app.crud.usuario import create_usuario
from app.crud.veterinaria import create_veterinaria
from app.database import Base, get_db
from app.main import app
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


def create_user(email: str) -> str:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo=email.split("@")[0],
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return token


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def crear_carrito_comprado(token: str, cantidad: int = 2) -> tuple[int, int, int, int]:
    """Carrito con pedido ya creado. Devuelve ids de carrito, pedido, detalle y producto."""
    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Carrito",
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
    id_producto = producto.id_producto
    id_veterinaria = veterinaria.id_veterinaria
    db.close()

    id_carrito = client.post("/carritos", json={}, headers=auth(token)).json()[
        "id_carrito"
    ]
    detalle = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_producto, "cantidad": cantidad},
        headers=auth(token),
    ).json()
    id_pedido = client.post(
        "/pedidos",
        json={
            "id_carrito": id_carrito,
            "id_veterinaria": id_veterinaria,
            "direccion_entrega": "Calle 10 #20-30",
        },
        headers=auth(token),
    ).json()["id_pedido"]
    return id_carrito, id_pedido, detalle["id_detalle_carrito"], id_producto


def test_carrito_comprado_es_inmutable():
    """Despues del pedido no se agrega, edita, borra ni reactiva el carrito."""
    reset_db()
    token = create_user("comprado@test.com")
    id_carrito, _, id_detalle, id_producto = crear_carrito_comprado(token)

    response = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_producto, "cantidad": 1},
        headers=auth(token),
    )
    assert response.status_code == 400

    response = client.patch(
        f"/carritos/{id_carrito}/detalles/{id_detalle}",
        json={"cantidad": 3},
        headers=auth(token),
    )
    assert response.status_code == 400

    response = client.delete(
        f"/carritos/{id_carrito}/detalles/{id_detalle}",
        headers=auth(token),
    )
    assert response.status_code == 400

    response = client.patch(
        f"/carritos/{id_carrito}",
        json={"estado": "abandonado"},
        headers=auth(token),
    )
    assert response.status_code == 400

    # El esquema solo acepta la transicion activo -> abandonado
    response = client.patch(
        f"/carritos/{id_carrito}",
        json={"estado": "activo"},
        headers=auth(token),
    )
    assert response.status_code == 422

    estado_final = client.get(f"/carritos/{id_carrito}", headers=auth(token))
    assert estado_final.json()["estado"] == "comprado"


def test_post_carritos_devuelve_siempre_el_carrito_activo():
    reset_db()
    token = create_user("unico@test.com")

    primera = client.post("/carritos", json={}, headers=auth(token))
    assert primera.status_code == 201

    segunda = client.post("/carritos", json={}, headers=auth(token))
    assert segunda.status_code == 200
    assert segunda.json()["id_carrito"] == primera.json()["id_carrito"]


def test_abandonar_carrito_permite_crear_uno_nuevo():
    reset_db()
    token = create_user("abandono@test.com")
    id_carrito = client.post("/carritos", json={}, headers=auth(token)).json()[
        "id_carrito"
    ]

    abandonado = client.patch(
        f"/carritos/{id_carrito}",
        json={"estado": "abandonado"},
        headers=auth(token),
    )
    assert abandonado.status_code == 200
    assert abandonado.json()["estado"] == "abandonado"

    nuevo = client.post("/carritos", json={}, headers=auth(token))
    assert nuevo.status_code == 201
    assert nuevo.json()["id_carrito"] != id_carrito


def test_base_de_datos_impide_dos_carritos_activos():
    """El indice parcial rechaza un segundo carrito activo del mismo usuario."""
    reset_db()
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Cliente Unico",
            correo_electronico="unico-db@test.com",
            contrasena="secret123",
        ),
    )
    id_usuario = usuario.id_usuario
    db.close()

    primera = TestingSessionLocal()
    create_carrito(primera, id_usuario, CarritoCompraCreate())
    primera.close()

    segunda = TestingSessionLocal()
    with pytest.raises(IntegrityError):
        create_carrito(segunda, id_usuario, CarritoCompraCreate())
    segunda.close()
