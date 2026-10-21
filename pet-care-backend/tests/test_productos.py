from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.usuario import create_usuario
from app.crud.veterinaria import create_veterinaria
from app.database import Base, get_db
from app.main import app
from app.models.usuario import Usuario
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


def create_user_and_token(
    email: str = "admin-producto@test.com", rol: str = "administrador"
) -> tuple[Usuario, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Administrador Producto",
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


def create_veterinaria_context() -> tuple[int, str]:
    usuario, token = create_user_and_token()
    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Central",
            direccion="Av. Principal 123",
            telefono="555123456",
        ),
    )
    db.close()
    return veterinaria.id_veterinaria, token


def product_payload(id_veterinaria: int, **kwargs) -> dict:
    payload = {
        "id_veterinaria": id_veterinaria,
        "nombre_producto": "Alimento premium",
        "descripcion": "Alimento para perros adultos",
        "categoria": "alimento",
        "precio_compra": "10.50",
        "precio_venta": "15.90",
        "stock": 8,
        "unidad_medida": "kg",
        "imagen_url": "https://example.com/alimento.jpg",
    }
    payload.update(kwargs)
    return payload


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_create_list_update_and_deactivate_producto():
    reset_db()
    id_veterinaria, token = create_veterinaria_context()

    response = client.post(
        "/productos", json=product_payload(id_veterinaria), headers=auth(token)
    )

    assert response.status_code == 201
    producto = response.json()
    assert producto["nombre_producto"] == "Alimento premium"
    assert Decimal(producto["precio_venta"]) == Decimal("15.90")
    assert producto["stock"] == 8
    assert producto["activo"] is True

    listado = client.get("/productos", headers=auth(token))
    assert listado.status_code == 200
    assert len(listado.json()) == 1

    id_producto = producto["id_producto"]
    response = client.patch(
        f"/productos/{id_producto}",
        json={"stock": 3, "precio_venta": "16.00"},
        headers=auth(token),
    )
    assert response.status_code == 200
    assert response.json()["stock"] == 3

    response = client.delete(f"/productos/{id_producto}", headers=auth(token))
    assert response.status_code == 200
    assert response.json()["activo"] is False
    assert client.get(f"/productos/{id_producto}", headers=auth(token)).status_code == 404


def test_producto_rechaza_veterinaria_invalida_y_campos_negativos():
    reset_db()
    _, token = create_user_and_token()

    response = client.post(
        "/productos",
        json=product_payload(9999),
        headers=auth(token),
    )
    assert response.status_code == 400

    response = client.post(
        "/productos",
        json=product_payload(9999, precio_venta="-1"),
        headers=auth(token),
    )
    assert response.status_code == 422


def test_cliente_no_puede_gestionar_productos():
    reset_db()
    _, token = create_user_and_token("cliente-producto@test.com", "cliente")
    response = client.post(
        "/productos",
        json=product_payload(1),
        headers=auth(token),
    )
    assert response.status_code == 403
