from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.mascota import create_mascota
from app.crud.recordatorio import create_recordatorio
from app.crud.usuario import create_usuario
from app.database import Base, get_db
from app.main import app
from app.models.mascota import Mascota
from app.models.usuario import Usuario
from app.schemas.mascota import MascotaCreate
from app.schemas.recordatorio import RecordatorioCreate
from app.schemas.usuario import UsuarioCreate


engine = create_engine(
    "sqlite:///:memory:",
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


client = TestClient(app)


@pytest.fixture(autouse=True)
def set_db_override():
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def create_user_and_token(email: str = "dueno-medicamento@test.com") -> tuple[Usuario, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Dueño Medicamento",
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return usuario, token


def create_pet_context(
    email: str = "dueno-medicamento@test.com",
) -> tuple[int, str]:
    usuario, token = create_user_and_token(email)
    db = TestingSessionLocal()
    mascota = create_mascota(
        db,
        usuario.id_usuario,
        MascotaCreate(
            nombre="Luna",
            especie="perro",
            raza="labrador",
            sexo="hembra",
            fecha_nacimiento=date(2020, 1, 15),
            peso_kg="18.50",
            color_mascota="dorado",
        ),
    )
    db.close()
    return mascota.id_mascota, token


def medication_payload(id_mascota: int, **kwargs) -> dict:
    data = {
        "id_mascota": id_mascota,
        "nombre_medicamento": "Amoxicilina",
        "dosis": "5",
        "unidad_medida": "ml",
        "frecuencia_administracion": "cada 12 horas",
        "fecha_inicio": "2026-09-17",
        "fecha_fin": "2026-09-24",
        "observaciones": "Administrar con alimento",
    }
    data.update(kwargs)
    return data


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_create_and_list_medicamentos_for_current_user():
    reset_db()
    id_mascota, token = create_pet_context()

    response = client.post(
        "/medicamentos",
        json=medication_payload(id_mascota),
        headers=auth(token),
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["nombre_medicamento"] == "Amoxicilina"
    assert payload["fecha_inicio"] == "2026-09-17"
    assert payload["activo"] is True

    listing = client.get("/medicamentos", headers=auth(token))
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_update_and_deactivate_medicamento():
    reset_db()
    id_mascota, token = create_pet_context()
    response = client.post(
        "/medicamentos",
        json=medication_payload(id_mascota),
        headers=auth(token),
    )
    id_medicamento = response.json()["id_medicamento"]

    response = client.patch(
        f"/medicamentos/{id_medicamento}",
        json={"dosis": "10", "unidad_medida": "mg"},
        headers=auth(token),
    )
    assert response.status_code == 200
    assert response.json()["dosis"] == "10"

    response = client.delete(
        f"/medicamentos/{id_medicamento}",
        headers=auth(token),
    )
    assert response.status_code == 200
    assert response.json()["activo"] is False
    assert client.get(
        f"/medicamentos/{id_medicamento}", headers=auth(token)
    ).status_code == 404


def test_rechaza_medicamento_de_otra_mascota_o_usuario():
    reset_db()
    id_mascota, token_owner = create_pet_context()
    response = client.post(
        "/medicamentos",
        json=medication_payload(id_mascota),
        headers=auth(token_owner),
    )
    id_medicamento = response.json()["id_medicamento"]
    _, token_other = create_user_and_token("otro-medicamento@test.com")

    response = client.get(
        f"/medicamentos/{id_medicamento}", headers=auth(token_other)
    )
    assert response.status_code == 404

    response = client.post(
        "/medicamentos",
        json=medication_payload(9999),
        headers=auth(token_owner),
    )
    assert response.status_code == 400


def test_valida_fechas_y_campos_de_texto():
    reset_db()
    id_mascota, token = create_pet_context()

    response = client.post(
        "/medicamentos",
        json=medication_payload(id_mascota, fecha_fin="2026-09-16"),
        headers=auth(token),
    )
    assert response.status_code == 422

    response = client.post(
        "/medicamentos",
        json=medication_payload(id_mascota, nombre_medicamento="   "),
        headers=auth(token),
    )
    assert response.status_code == 422


def test_recordatorio_opcional_debe_corresponder_a_la_mascota():
    reset_db()
    id_mascota, token = create_pet_context()
    db = TestingSessionLocal()
    recordatorio = create_recordatorio(
        db,
        RecordatorioCreate(
            id_mascota=id_mascota,
            titulo="Dar medicamento",
            tipo="medicamento",
            fecha_programada=date.today() + timedelta(days=1),
        ),
    )
    db.close()

    response = client.post(
        "/medicamentos",
        json=medication_payload(id_mascota, id_recordatorio=recordatorio.id_recordatorio),
        headers=auth(token),
    )
    assert response.status_code == 201
    assert response.json()["id_recordatorio"] == recordatorio.id_recordatorio

    response = client.post(
        "/medicamentos",
        json=medication_payload(id_mascota, id_recordatorio=9999),
        headers=auth(token),
    )
    assert response.status_code == 400
