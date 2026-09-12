from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.usuario import create_usuario
from app.database import Base, get_db
from app.main import app
from app.models.mascota import Mascota
from app.models.usuario import Usuario
from app.schemas.usuario import UsuarioCreate


SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def create_user_and_token(email: str = "dueno@test.com") -> tuple[Usuario, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Dueño Test",
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return usuario, token


def test_create_and_list_mascotas_for_current_user():
    reset_db()
    _, token = create_user_and_token()

    response = client.post(
        "/mascotas",
        json={
            "nombre": "Luna",
            "especie": "Perro",
            "raza": "Labrador",
            "sexo": "hembra",
            "peso_kg": "18.50",
            "numero_chip": "CHIP-001",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["nombre"] == "Luna"
    assert payload["id_usuario"] > 0

    listing = client.get(
        "/mascotas/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_cannot_access_other_users_pets():
    reset_db()
    _, token_owner = create_user_and_token("owner@test.com")
    _, other_token = create_user_and_token("another@test.com")

    db = TestingSessionLocal()
    mascota = Mascota(
        id_usuario=1,
        nombre="Max",
        especie="Gato",
        activo=True,
    )
    db.add(mascota)
    db.commit()
    db.refresh(mascota)
    db.close()

    response = client.get(
        f"/mascotas/{mascota.id_mascota}",
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Mascota no encontrada"

    response = client.patch(
        f"/mascotas/{mascota.id_mascota}",
        json={"nombre": "Otro nombre"},
        headers={"Authorization": f"Bearer {token_owner}"},
    )
    assert response.status_code == 200
    assert response.json()["nombre"] == "Otro nombre"


def test_soft_delete_pet():
    reset_db()
    _, token = create_user_and_token()

    response = client.post(
        "/mascotas",
        json={"nombre": "Milo", "especie": "Perro"},
        headers={"Authorization": f"Bearer {token}"},
    )
    mascota_id = response.json()["id_mascota"]

    response = client.delete(
        f"/mascotas/{mascota_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["activo"] is False

    response = client.get(
        f"/mascotas/{mascota_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 404
