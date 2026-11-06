from datetime import datetime, timedelta, date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.cita_veterinaria import create_cita
from app.crud.mascota import create_mascota
from app.crud.medicamento import create_medicamento
from app.crud.profesional import create_profesional
from app.crud.recordatorio import create_recordatorio
from app.crud.usuario import create_usuario
from app.crud.vacuna import create_vacuna
from app.crud.veterinaria import create_veterinaria
from app.database import Base, get_db
from app.main import app
from app.models.usuario import Usuario
from app.schemas.cita_veterinaria import CitaVeterinariaCreate
from app.schemas.mascota import MascotaCreate
from app.schemas.medicamento import MedicamentoCreate
from app.schemas.profesional import ProfesionalCreate
from app.schemas.recordatorio import RecordatorioCreate
from app.schemas.usuario import UsuarioCreate
from app.schemas.vacuna import VacunaCreate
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
            nombre_completo="Dueno Murcielago",
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return usuario, token


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def crear_contexto_completo(id_usuario: int) -> dict:
    """Mascota con vacuna, medicamento, recordatorio y cita. Devuelve los ids."""
    db = TestingSessionLocal()
    mascota = create_mascota(
        db,
        id_usuario,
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
    vacuna = create_vacuna(
        db,
        VacunaCreate(
            id_mascota=mascota.id_mascota,
            nombre_vacuna="Rabia",
            fecha_aplicacion=date(2024, 1, 10),
        ),
    )
    medicamento = create_medicamento(
        db,
        MedicamentoCreate(
            id_mascota=mascota.id_mascota,
            nombre_medicamento="Amoxicilina",
            dosis="50 mg",
            fecha_inicio=date(2024, 2, 1),
        ),
    )
    recordatorio = create_recordatorio(
        db,
        RecordatorioCreate(
            id_mascota=mascota.id_mascota,
            titulo="Dosis de la tarde",
            tipo="medicacion",
            fecha_programada=datetime.now() + timedelta(days=1),
        ),
    )
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Central",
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
            numero_registro_profesional="REG-100",
        ),
    )
    cita = create_cita(
        db,
        CitaVeterinariaCreate(
            id_mascota=mascota.id_mascota,
            id_profesional=profesional.id_profesional,
            id_veterinaria=veterinaria.id_veterinaria,
            fecha_cita=datetime.now() + timedelta(days=3),
            motivo="control general",
        ),
    )
    ids = {
        "id_mascota": mascota.id_mascota,
        "id_vacuna": vacuna.id_vacuna,
        "id_medicamento": medicamento.id_medicamento,
        "id_recordatorio": recordatorio.id_recordatorio,
        "id_cita": cita.id_cita,
    }
    db.close()
    return ids


def test_mascota_desactivada_oculta_todos_sus_registros():
    """La baja logica de una mascota oculta su historial en los cuatro modulos."""
    reset_db()
    usuario, token = create_user("softdelete@test.com")
    ids = crear_contexto_completo(usuario.id_usuario)

    assert client.delete(
        f"/mascotas/{ids['id_mascota']}", headers=auth(token)
    ).status_code == 200

    assert client.get("/vacunas", headers=auth(token)).json() == []
    assert client.get("/medicamentos", headers=auth(token)).json() == []
    assert client.get("/recordatorios", headers=auth(token)).json() == []
    assert client.get("/citas-veterinarias", headers=auth(token)).json() == []


def test_detalle_de_registros_de_mascota_desactivada_da_404():
    reset_db()
    usuario, token = create_user("softdelete2@test.com")
    ids = crear_contexto_completo(usuario.id_usuario)
    client.delete(f"/mascotas/{ids['id_mascota']}", headers=auth(token))

    assert (
        client.get(f"/vacunas/{ids['id_vacuna']}", headers=auth(token)).status_code
        == 404
    )
    assert (
        client.get(
            f"/medicamentos/{ids['id_medicamento']}", headers=auth(token)
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/recordatorios/{ids['id_recordatorio']}", headers=auth(token)
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/citas-veterinarias/{ids['id_cita']}", headers=auth(token)
        ).status_code
        == 404
    )
