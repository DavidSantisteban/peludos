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


def create_user(email: str, rol: str = "cliente") -> str:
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
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return token


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def crear_pedido(token: str, cantidad: int = 2) -> tuple[int, int]:
    """Carrito con pedido pendiente. Devuelve (id_pedido, id_veterinaria)."""
    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Permiso",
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
    response = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_producto, "cantidad": cantidad},
        headers=auth(token),
    )
    assert response.status_code == 201

    pedido = client.post(
        "/pedidos",
        json={
            "id_carrito": id_carrito,
            "id_veterinaria": id_veterinaria,
            "metodo_pago": "efectivo",
            "direccion_entrega": "Calle 10 #20-30",
        },
        headers=auth(token),
    )
    assert pedido.status_code == 201
    return pedido.json()["id_pedido"], id_veterinaria


def crear_gestor(email: str, id_veterinaria: int) -> str:
    """Cuenta con rol 'gestor' + ficha vinculada a la veterinaria.

    Desde F3 quien confirma y despacha pedidos es la clinica (su
    gestor), no el admin del sistema.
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


def test_cliente_no_puede_cambiar_estado_ni_fecha_entrega():
    reset_db()
    token_cliente = create_user("permiso@test.com")
    id_pedido, id_vet = crear_pedido(token_cliente)
    token_gestor = crear_gestor("gestor-permiso@test.com", id_vet)

    # El schema del cliente no acepta estos campos: rechazo de validacion.
    response = client.patch(
        f"/pedidos/{id_pedido}",
        json={
            "estado_pedido": "entregado",
            "fecha_entrega": "2030-01-01T12:00:00",
        },
        headers=auth(token_cliente),
    )
    assert response.status_code == 422

    estado = client.get(f"/pedidos/{id_pedido}", headers=auth(token_cliente)).json()
    assert estado["estado_pedido"] == "pendiente"
    assert estado["fecha_entrega"] is None

    # El gestor de la clinica si puede cambiar el estado
    confirmado = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "confirmado"},
        headers=auth(token_gestor),
    )
    assert confirmado.status_code == 200
    assert confirmado.json()["estado_pedido"] == "confirmado"


def test_cliente_edita_direccion_y_metodo_pago_mientras_pendiente():
    reset_db()
    token_cliente = create_user("editable@test.com")
    id_pedido, _ = crear_pedido(token_cliente)

    response = client.patch(
        f"/pedidos/{id_pedido}",
        json={
            "metodo_pago": "tarjeta",
            "direccion_entrega": "Carrera 4 #10-20",
            "notas": "dejar en portería",
        },
        headers=auth(token_cliente),
    )
    assert response.status_code == 200
    assert response.json()["metodo_pago"] == "tarjeta"
    assert response.json()["direccion_entrega"] == "Carrera 4 #10-20"


def test_cliente_no_edita_un_pedido_confirmado():
    reset_db()
    token_cliente = create_user("firmado@test.com")
    id_pedido, id_vet = crear_pedido(token_cliente)
    token_gestor = crear_gestor("gestor-firmado@test.com", id_vet)
    assert (
        client.patch(
            f"/pedidos/{id_pedido}/estado",
            json={"estado_pedido": "confirmado"},
            headers=auth(token_gestor),
        ).status_code
        == 200
    )

    response = client.patch(
        f"/pedidos/{id_pedido}",
        json={"direccion_entrega": "Nueva dirección"},
        headers=auth(token_cliente),
    )
    assert response.status_code == 400


def test_cliente_no_confirma_su_propio_pedido():
    """Confirmar es del despacho (profesional/admin): el cliente no puede."""
    reset_db()
    token_cliente = create_user("rol-pedido@test.com")
    id_pedido, _ = crear_pedido(token_cliente)

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "confirmado"},
        headers=auth(token_cliente),
    )
    assert response.status_code == 400
    # el pedido sigue pendiente
    estado = client.get(f"/pedidos/{id_pedido}", headers=auth(token_cliente)).json()
    assert estado["estado_pedido"] == "pendiente"


def test_mi_veterinaria_muestra_quien_pidio_y_que_compro():
    """El personal ve el detalle para despachar: cliente e items."""
    reset_db()
    token_cliente = create_user("comprador-vet@test.com")
    id_pedido, id_vet = crear_pedido(token_cliente)
    token_gestor = crear_gestor("gestor-detalle@test.com", id_vet)

    pedidos = client.get("/pedidos/mi-veterinaria", headers=auth(token_gestor))
    assert pedidos.status_code == 200
    pedido = next(p for p in pedidos.json() if p["id_pedido"] == id_pedido)
    assert pedido["cliente_nombre"] == "comprador-vet"
    assert pedido["items"][0]["nombre_producto"] == "Alimento premium"
    assert pedido["items"][0]["cantidad"] == 2
