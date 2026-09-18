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
