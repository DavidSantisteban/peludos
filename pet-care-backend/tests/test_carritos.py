from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.producto import create_producto
from app.crud.usuario import create_usuario
from app.crud.veterinaria import create_veterinaria
from app.database import Base, get_db
from app.main import app
from app.models.usuario import Usuario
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
            nombre_completo="Cliente Carrito",
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return usuario, token


def create_product() -> int:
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
    db.close()
    return producto.id_producto


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_usuario_gestiona_carrito_y_detalles():
    reset_db()
    _, token = create_user("carrito@test.com")
    id_producto = create_product()

    response = client.post("/carritos", json={}, headers=auth(token))
    assert response.status_code == 201
    id_carrito = response.json()["id_carrito"]

    response = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_producto, "cantidad": 2},
        headers=auth(token),
    )
    assert response.status_code == 201
    detalle = response.json()
    assert Decimal(detalle["precio_unitario"]) == Decimal("15.90")
    assert Decimal(detalle["subtotal"]) == Decimal("31.80")

    response = client.patch(
        f"/carritos/{id_carrito}/detalles/{detalle['id_detalle_carrito']}",
        json={"cantidad": 3},
        headers=auth(token),
    )
    assert response.status_code == 200
    assert Decimal(response.json()["subtotal"]) == Decimal("47.70")

    assert client.get(f"/carritos/{id_carrito}/detalles", headers=auth(token)).status_code == 200
    assert client.delete(
        f"/carritos/{id_carrito}/detalles/{detalle['id_detalle_carrito']}",
        headers=auth(token),
    ).status_code == 204


def test_usuario_no_puede_ver_carrito_ajeno_y_se_valida_stock():
    reset_db()
    _, owner_token = create_user("dueno-carrito@test.com")
    _, other_token = create_user("otro-carrito@test.com")
    id_producto = create_product()
    id_carrito = client.post("/carritos", json={}, headers=auth(owner_token)).json()[
        "id_carrito"
    ]

    response = client.get(f"/carritos/{id_carrito}", headers=auth(other_token))
    assert response.status_code == 404

    response = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_producto, "cantidad": 9},
        headers=auth(owner_token),
    )
    assert response.status_code == 400


def test_actualizar_o_sumar_en_carrito_sincroniza_precio_vigente():
    reset_db()
    _, token = create_user("precio-carrito@test.com")
    id_producto = create_product()
    id_carrito = client.post("/carritos", json={}, headers=auth(token)).json()[
        "id_carrito"
    ]

    primera = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_producto, "cantidad": 2},
        headers=auth(token),
    )
    assert primera.status_code == 201
    id_detalle = primera.json()["id_detalle_carrito"]

    # La clinica sube el precio del producto de 15.90 a 25.00
    from app.models.producto import Producto

    db = TestingSessionLocal()
    prod = db.query(Producto).filter_by(id_producto=id_producto).one()
    prod.precio_venta = Decimal("25.00")
    db.commit()
    db.close()

    editado = client.patch(
        f"/carritos/{id_carrito}/detalles/{id_detalle}",
        json={"cantidad": 3},
        headers=auth(token),
    )
    assert editado.status_code == 200
    assert Decimal(editado.json()["precio_unitario"]) == Decimal("25.00")
    assert Decimal(editado.json()["subtotal"]) == Decimal("75.00")

    # Sube otra vez a 30.00 y el cliente suma 1 unidad con POST
    db = TestingSessionLocal()
    prod = db.query(Producto).filter_by(id_producto=id_producto).one()
    prod.precio_venta = Decimal("30.00")
    db.commit()
    db.close()

    sumado = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_producto, "cantidad": 1},
        headers=auth(token),
    )
    assert sumado.status_code == 200
    assert sumado.json()["cantidad"] == 4
    assert Decimal(sumado.json()["precio_unitario"]) == Decimal("30.00")
    assert Decimal(sumado.json()["subtotal"]) == Decimal("120.00")


def test_rechaza_mezclar_productos_de_distintas_veterinarias_en_carrito():
    reset_db()
    _, token = create_user("mezcla-vet@test.com")
    id_prod_a = create_product()
    id_prod_b = create_product()
    id_carrito = client.post("/carritos", json={}, headers=auth(token)).json()[
        "id_carrito"
    ]

    primero = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_prod_a, "cantidad": 1},
        headers=auth(token),
    )
    assert primero.status_code == 201

    segundo = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_prod_b, "cantidad": 1},
        headers=auth(token),
    )
    assert segundo.status_code == 400
    assert "veterinaria" in segundo.json()["detail"].lower()
