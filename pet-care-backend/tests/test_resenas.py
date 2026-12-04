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


def create_context() -> tuple[str, int]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Cliente Reseña",
            correo_electronico="resena@test.com",
            contrasena="secret123",
        ),
    )
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Reseñas",
            direccion="Av. Principal 123",
            telefono="555123456",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return token, veterinaria.id_veterinaria


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_crea_actualiza_lista_y_desactiva_resena_actualizando_promedio():
    reset_db()
    token, id_veterinaria = create_context()

    response = client.post(
        "/resenas",
        json={
            "id_veterinaria": id_veterinaria,
            "calificacion": 5,
            "comentario": "Excelente atención",
        },
        headers=auth(token),
    )

    assert response.status_code == 201
    id_resena = response.json()["id_resena"]
    assert response.json()["comentario"] == "Excelente atención"

    response = client.patch(
        f"/resenas/{id_resena}",
        json={"calificacion": 3},
        headers=auth(token),
    )
    assert response.status_code == 200
    assert response.json()["calificacion"] == 3

    db = TestingSessionLocal()
    from app.models.veterinaria import Veterinaria

    veterinaria = db.query(Veterinaria).filter_by(id_veterinaria=id_veterinaria).one()
    assert veterinaria.calificacion_promedio == Decimal("3.00")
    db.close()

    listado = client.get(f"/resenas/veterinaria/{id_veterinaria}", headers=auth(token))
    assert listado.status_code == 200
    assert len(listado.json()) == 1

    response = client.delete(f"/resenas/{id_resena}", headers=auth(token))
    assert response.status_code == 200
    assert response.json()["activo"] is False

    assert (
        client.get(f"/resenas/veterinaria/{id_veterinaria}", headers=auth(token)).json()
        == []
    )
    db = TestingSessionLocal()
    veterinaria = db.query(Veterinaria).filter_by(id_veterinaria=id_veterinaria).one()
    assert veterinaria.calificacion_promedio == Decimal("0.00")
    db.close()


def test_resena_rechaza_calificacion_fuera_de_rango_y_veterinaria_invalida():
    reset_db()
    token, _ = create_context()

    response = client.post(
        "/resenas",
        json={"id_veterinaria": 9999, "calificacion": 0},
        headers=auth(token),
    )
    assert response.status_code == 422

    response = client.post(
        "/resenas",
        json={"id_veterinaria": 9999, "calificacion": 5},
        headers=auth(token),
    )
    assert response.status_code == 400


def crear_pedido_entregado(db, id_usuario: int, id_veterinaria: int) -> int:
    """Pedido entregado con su carrito comprado, para reseñar."""
    from app.models.carrito_compra import CarritoCompra
    from app.models.pedido import Pedido

    carrito = CarritoCompra(id_usuario=id_usuario, estado="comprado")
    db.add(carrito)
    db.flush()
    pedido = Pedido(
        id_usuario=id_usuario,
        id_veterinaria=id_veterinaria,
        id_carrito=carrito.id_carrito,
        total=Decimal("10.00"),
        estado_pedido="entregado",
        direccion_entrega="Av. Principal 123",
    )
    db.add(pedido)
    db.commit()
    return pedido.id_pedido


def test_una_sola_resena_activa_por_pedido():
    """Regla nueva: reseñar el mismo pedido dos veces devuelve 400.

    Y desactivar la reseña libera el pedido para reseñarlo de nuevo.
    """
    reset_db()
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Cliente Reseña",
            correo_electronico="resena-pedido@test.com",
            contrasena="secret123",
        ),
    )
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Reseñas",
            direccion="Av. Principal 123",
            telefono="555123456",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    id_usuario, id_vet = usuario.id_usuario, veterinaria.id_veterinaria
    id_pedido = crear_pedido_entregado(db, id_usuario, id_vet)
    db.close()

    cuerpo = {
        "id_veterinaria": id_vet,
        "id_pedido": id_pedido,
        "calificacion": 5,
        "comentario": "Todo llegó en tiempo",
    }
    primera = client.post("/resenas", json=cuerpo, headers=auth(token))
    assert primera.status_code == 201
    id_resena = primera.json()["id_resena"]

    duplicada = client.post("/resenas", json=cuerpo, headers=auth(token))
    assert duplicada.status_code == 400
    assert "Ya enviaste una reseña" in duplicada.json()["detail"]

    # un pedido distinto del mismo usuario si se puede reseñar
    db = TestingSessionLocal()
    otro_pedido = crear_pedido_entregado(db, id_usuario, id_vet)
    db.close()
    otra = client.post(
        "/resenas",
        json={**cuerpo, "id_pedido": otro_pedido},
        headers=auth(token),
    )
    assert otra.status_code == 201

    # desactivar la primera libera su pedido para reseñar de nuevo
    assert client.delete(f"/resenas/{id_resena}", headers=auth(token)).status_code == 200
    re_resena = client.post("/resenas", json=cuerpo, headers=auth(token))
    assert re_resena.status_code == 201


def test_resena_rechaza_pedido_pendiente_o_cancelado():
    reset_db()
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Cliente Reseña",
            correo_electronico="resena-estado@test.com",
            contrasena="secret123",
        ),
    )
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Reseñas",
            direccion="Av. Principal 123",
            telefono="555123456",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    id_usuario, id_vet = usuario.id_usuario, veterinaria.id_veterinaria

    from app.models.carrito_compra import CarritoCompra
    from app.models.pedido import Pedido

    for estado in ("pendiente", "cancelado"):
        car = CarritoCompra(id_usuario=id_usuario, estado="comprado")
        db.add(car)
        db.flush()
        ped = Pedido(
            id_usuario=id_usuario,
            id_veterinaria=id_vet,
            id_carrito=car.id_carrito,
            total=Decimal("10.00"),
            estado_pedido=estado,
            direccion_entrega="Calle 1",
        )
        db.add(ped)
        db.commit()
        id_ped = ped.id_pedido

        resp = client.post(
            "/resenas",
            json={
                "id_veterinaria": id_vet,
                "id_pedido": id_ped,
                "calificacion": 1,
                "comentario": "No deberia pasar",
            },
            headers=auth(token),
        )
        assert resp.status_code == 400
    db.close()
