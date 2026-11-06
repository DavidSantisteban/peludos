from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.carrito_compra import create_carrito
from app.crud.producto import create_producto
from app.crud.profesional import create_profesional
from app.crud.usuario import create_usuario
from app.crud.veterinaria import create_veterinaria
from app.database import Base, get_db
from app.main import app
from app.models.usuario import Usuario
from app.schemas.carrito_compra import CarritoCompraCreate
from app.schemas.producto import ProductoCreate
from app.schemas.profesional import ProfesionalCreate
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


def create_user(email: str, rol: str = "cliente") -> tuple[Usuario, str]:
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
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return usuario, token


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def crear_veterinaria_con_catalogo() -> tuple[int, int]:
    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Cascada",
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
    profesional = create_profesional(
        db,
        ProfesionalCreate(
            id_veterinaria=veterinaria.id_veterinaria,
            nombre_completo="Dra. Elena Ruiz",
            especialidad="medicina general",
            numero_registro_profesional="REG-200",
        ),
    )
    ids = (
        veterinaria.id_veterinaria,
        producto.id_producto,
        profesional.id_profesional,
    )
    db.close()
    return ids


def test_veterinaria_inactiva_oculta_productos_y_profesionales():
    """Desactivar una veterinaria esconde su catalogo y su personal."""
    reset_db()
    _, token_admin = create_user("admin-cascada@test.com", rol="administrador")
    _, token_cliente = create_user("cascada@test.com")
    id_vet, id_prod, id_prof = crear_veterinaria_con_catalogo()

    assert [p["id_producto"] for p in client.get("/productos", headers=auth(token_admin)).json()] == [id_prod]
    assert client.get(f"/productos/{id_prod}", headers=auth(token_admin)).status_code == 200
    assert [q["id_profesional"] for q in client.get("/profesionales", headers=auth(token_admin)).json()] == [id_prof]

    response = client.delete(f"/veterinarias/{id_vet}", headers=auth(token_admin))
    assert response.status_code == 200

    assert client.get("/productos", headers=auth(token_admin)).json() == []
    assert client.get(f"/productos/{id_prod}", headers=auth(token_admin)).status_code == 404
    assert client.get("/profesionales", headers=auth(token_admin)).json() == []
    assert client.get(f"/profesionales/{id_prof}", headers=auth(token_admin)).status_code == 404


def test_no_se_agrega_producto_de_veterinaria_inactiva_al_carrito():
    reset_db()
    _, token_admin = create_user("admin-cascada2@test.com", rol="administrador")
    usuario, token_cliente = create_user("cascada2@test.com")
    id_vet, id_prod, _ = crear_veterinaria_con_catalogo()

    id_carrito = client.post("/carritos", json={}, headers=auth(token_cliente)).json()[
        "id_carrito"
    ]
    assert (
        client.post(
            f"/carritos/{id_carrito}/detalles",
            json={"id_producto": id_prod, "cantidad": 1},
            headers=auth(token_cliente),
        ).status_code
        == 201
    )

    client.delete(f"/veterinarias/{id_vet}", headers=auth(token_admin))

    response = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_prod, "cantidad": 1},
        headers=auth(token_cliente),
    )
    assert response.status_code == 400


def test_pedido_de_veterinaria_inactiva_se_rechaza():
    reset_db()
    _, token_admin = create_user("admin-cascada3@test.com", rol="administrador")
    usuario, token_cliente = create_user("cascada3@test.com")
    id_vet, id_prod, _ = crear_veterinaria_con_catalogo()

    id_carrito = client.post("/carritos", json={}, headers=auth(token_cliente)).json()[
        "id_carrito"
    ]
    client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_prod, "cantidad": 2},
        headers=auth(token_cliente),
    )

    client.delete(f"/veterinarias/{id_vet}", headers=auth(token_admin))

    response = client.post(
        "/pedidos",
        json={
            "id_carrito": id_carrito,
            "id_veterinaria": id_vet,
            "direccion_entrega": "Calle 10 #20-30",
        },
        headers=auth(token_cliente),
    )
    assert response.status_code == 400
