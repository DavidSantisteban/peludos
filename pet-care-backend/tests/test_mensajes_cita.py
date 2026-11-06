from datetime import datetime, timedelta, date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.cita_veterinaria import create_cita
from app.crud.mascota import create_mascota
from app.crud.profesional import create_profesional
from app.crud.usuario import create_usuario
from app.crud.veterinaria import create_veterinaria
from app.database import Base, get_db
from app.main import app
from app.models.usuario import Usuario
from app.schemas.cita_veterinaria import CitaVeterinariaCreate
from app.schemas.mascota import MascotaCreate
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


def create_user(email: str) -> tuple[Usuario, str]:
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
    return usuario, token


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def crear_cita_ajena() -> tuple[int, int]:
    """Veterinaria y cita de una mascota de otro usuario. Devuelve (id_vet, id_cita)."""
    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Mensaje",
            direccion="Av. Principal 123",
            telefono="555123456",
        ),
    )
    profesional = create_profesional(
        db,
        ProfesionalCreate(
            id_veterinaria=veterinaria.id_veterinaria,
            nombre_completo="Dra. Elena Ruiz",
            especialidad="medicina general",
            numero_registro_profesional="REG-300",
        ),
    )
    ids = (veterinaria.id_veterinaria, profesional.id_profesional)
    db.close()
    return ids


def test_participante_puede_escribir_en_el_hilo_de_su_cita():
    reset_db()
    dueno, token_dueno = create_user("dueno-cita@test.com")
    tercero, _ = create_user("receptor@test.com")
    id_vet, id_prof = crear_cita_ajena()
    db = TestingSessionLocal()
    mascota = create_mascota(
        db,
        dueno.id_usuario,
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
    cita = create_cita(
        db,
        CitaVeterinariaCreate(
            id_mascota=mascota.id_mascota,
            id_profesional=id_prof,
            id_veterinaria=id_vet,
            fecha_cita=datetime.now() + timedelta(days=3),
            motivo="control general",
        ),
    )
    id_cita = cita.id_cita
    db.close()

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": tercero.id_usuario,
            "id_veterinaria": id_vet,
            "id_cita": id_cita,
            "contenido": "¿La consulta sigue a la misma hora?",
        },
        headers=auth(token_dueno),
    )
    assert response.status_code == 201
    assert response.json()["id_cita"] == id_cita


def test_usuario_ajeno_no_puede_inyectar_mensajes_en_cita_ajena():
    """Solo el cliente de la cita puede escribir en su hilo."""
    reset_db()
    dueno, _ = create_user("dueno-cita2@test.com")
    _, token_atacante = create_user("atacante@test.com")
    tercero, token_tercero = create_user("tercero@test.com")
    id_vet, id_prof = crear_cita_ajena()
    db = TestingSessionLocal()
    mascota = create_mascota(
        db,
        dueno.id_usuario,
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
    cita = create_cita(
        db,
        CitaVeterinariaCreate(
            id_mascota=mascota.id_mascota,
            id_profesional=id_prof,
            id_veterinaria=id_vet,
            fecha_cita=datetime.now() + timedelta(days=3),
            motivo="control general",
        ),
    )
    id_cita = cita.id_cita
    db.close()

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": tercero.id_usuario,
            "id_veterinaria": id_vet,
            "id_cita": id_cita,
            "contenido": "mensaje inyectado",
        },
        headers=auth(token_atacante),
    )
    assert response.status_code == 403


def test_veterinaria_inconsistente_con_la_cita_es_rechazada():
    reset_db()
    dueno, token_dueno = create_user("dueno-cita3@test.com")
    tercero, _ = create_user("receptor3@test.com")
    id_vet, id_prof = crear_cita_ajena()
    db = TestingSessionLocal()
    mascota = create_mascota(
        db,
        dueno.id_usuario,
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
    cita = create_cita(
        db,
        CitaVeterinariaCreate(
            id_mascota=mascota.id_mascota,
            id_profesional=id_prof,
            id_veterinaria=id_vet,
            fecha_cita=datetime.now() + timedelta(days=3),
            motivo="control general",
        ),
    )
    id_cita = cita.id_cita
    db.close()

    otra = TestingSessionLocal()
    otra_vet = create_veterinaria(
        otra,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Otra",
            direccion="Calle 9 #9-9",
            telefono="555987654",
        ),
    )
    id_otra = otra_vet.id_veterinaria
    otra.close()

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": tercero.id_usuario,
            "id_veterinaria": id_otra,
            "id_cita": id_cita,
            "contenido": "mensaje con referencia cruzada",
        },
        headers=auth(token_dueno),
    )
    assert response.status_code == 400


def test_cita_inexistente_es_rechazada():
    reset_db()
    dueno, token_dueno = create_user("dueno-cita4@test.com")
    prof, _ = create_user("prof@test.com")

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": prof.id_usuario,
            "id_cita": 9999,
            "contenido": "mensaje a cita inexistente",
        },
        headers=auth(token_dueno),
    )
    assert response.status_code == 400
