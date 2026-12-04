from datetime import date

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


def create_user_and_token(email: str = "dueno-vacuna@test.com") -> tuple[Usuario, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Dueño Vacuna",
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return usuario, token


def create_pet_context(email: str = "dueno-vacuna@test.com") -> tuple[int, str]:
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


def vaccine_payload(id_mascota: int, **kwargs) -> dict:
    data = {
        "id_mascota": id_mascota,
        "nombre_vacuna": "Rabia",
        "fecha_aplicacion": "2026-09-17",
        "fecha_proxima_dosis": "2027-09-17",
        "numero_dosis": 1,
        "lote": "RAB-123",
        "veterinario_nombre": "Dra. Ana Perez",
    }
    data.update(kwargs)
    return data


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_create_and_list_vacunas_for_current_user():
    reset_db()
    id_mascota, token = create_pet_context()

    response = client.post(
        "/vacunas", json=vaccine_payload(id_mascota), headers=auth(token)
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["nombre_vacuna"] == "Rabia"
    assert payload["numero_dosis"] == 1

    listing = client.get("/vacunas", headers=auth(token))
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_update_and_delete_vacuna():
    reset_db()
    id_mascota, token = create_pet_context()
    response = client.post(
        "/vacunas", json=vaccine_payload(id_mascota), headers=auth(token)
    )
    id_vacuna = response.json()["id_vacuna"]

    response = client.patch(
        f"/vacunas/{id_vacuna}",
        json={"numero_dosis": 2, "lote": "RAB-456"},
        headers=auth(token),
    )
    assert response.status_code == 200
    assert response.json()["numero_dosis"] == 2

    response = client.delete(f"/vacunas/{id_vacuna}", headers=auth(token))
    assert response.status_code == 204
    assert client.get(f"/vacunas/{id_vacuna}", headers=auth(token)).status_code == 404
    assert client.get("/vacunas", headers=auth(token)).json() == []

    # Soft-delete: el registro sigue en la base con activo=False
    db = TestingSessionLocal()
    try:
        from app.models.vacuna import Vacuna

        vacuna_db = db.query(Vacuna).filter(Vacuna.id_vacuna == id_vacuna).first()
        assert vacuna_db is not None
        assert vacuna_db.activo is False
    finally:
        db.close()


def test_rechaza_vacuna_de_otra_mascota_o_usuario():
    reset_db()
    id_mascota, token_owner = create_pet_context()
    response = client.post(
        "/vacunas", json=vaccine_payload(id_mascota), headers=auth(token_owner)
    )
    id_vacuna = response.json()["id_vacuna"]
    _, token_other = create_user_and_token("otro-vacuna@test.com")

    response = client.get(f"/vacunas/{id_vacuna}", headers=auth(token_other))
    assert response.status_code == 404

    response = client.post(
        "/vacunas", json=vaccine_payload(9999), headers=auth(token_owner)
    )
    assert response.status_code == 400


def test_valida_fechas_campos_y_dosis():
    reset_db()
    id_mascota, token = create_pet_context()

    for invalid_payload in (
        vaccine_payload(id_mascota, fecha_proxima_dosis="2026-09-16"),
        vaccine_payload(id_mascota, nombre_vacuna="   "),
        vaccine_payload(id_mascota, numero_dosis=0),
    ):
        response = client.post(
            "/vacunas", json=invalid_payload, headers=auth(token)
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
            titulo="Refuerzo antirrábico",
            tipo="vacuna",
            fecha_programada=date(2027, 9, 17),
        ),
    )
    db.close()

    response = client.post(
        "/vacunas",
        json=vaccine_payload(
            id_mascota, id_recordatorio=recordatorio.id_recordatorio
        ),
        headers=auth(token),
    )
    assert response.status_code == 201
    assert response.json()["id_recordatorio"] == recordatorio.id_recordatorio

    response = client.post(
        "/vacunas",
        json=vaccine_payload(id_mascota, id_recordatorio=9999),
        headers=auth(token),
    )
    assert response.status_code == 400


def test_update_con_rango_de_fechas_invalido_es_rechazado():
    reset_db()
    id_mascota, token = create_pet_context()
    vacuna = client.post(
        "/vacunas", json=vaccine_payload(id_mascota), headers=auth(token)
    )
    assert vacuna.status_code == 201
    id_vacuna = vacuna.json()["id_vacuna"]

    response = client.patch(
        f"/vacunas/{id_vacuna}",
        json={
            "fecha_aplicacion": "2027-09-17",
            "fecha_proxima_dosis": "2026-09-17",
        },
        headers=auth(token),
    )
    assert response.status_code == 422


def test_filtra_vacunas_por_id_mascota():
    reset_db()
    usuario, token = create_user_and_token("filtro-vac@test.com")
    db = TestingSessionLocal()
    m1 = create_mascota(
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
    m2 = create_mascota(
        db,
        usuario.id_usuario,
        MascotaCreate(
            nombre="Mishi",
            especie="gato",
            raza="siames",
            sexo="hembra",
            fecha_nacimiento=date(2021, 3, 10),
            peso_kg="4.20",
            color_mascota="crema",
        ),
    )
    id_m1, id_m2 = m1.id_mascota, m2.id_mascota
    db.close()

    assert client.post("/vacunas", json=vaccine_payload(id_m1), headers=auth(token)).status_code == 201
    assert client.post("/vacunas", json=vaccine_payload(id_m2, nombre_vacuna="Triple Felina"), headers=auth(token)).status_code == 201

    filtradas = client.get(f"/vacunas?id_mascota={id_m1}", headers=auth(token))
    assert filtradas.status_code == 200
    assert len(filtradas.json()) == 1
    assert filtradas.json()[0]["id_mascota"] == id_m1
