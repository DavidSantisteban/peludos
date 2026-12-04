from datetime import date, datetime, timedelta, timezone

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
from app.schemas.cita_veterinaria import CitaVeterinariaCreate
from app.schemas.mascota import MascotaCreate
from app.schemas.profesional import ProfesionalCreate
from app.schemas.usuario import UsuarioCreate
from app.schemas.veterinaria import VeterinariaCreate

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


client = TestClient(app)


@pytest.fixture(autouse=True)
def set_db_override():
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def create_user_and_token(email: str = "usuario@test.com", rol: str = "cliente") -> tuple[int, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Usuario Test",
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    if rol != "cliente":
        usuario.rol = rol
        db.commit()
        db.refresh(usuario)
    token = create_access_token({"sub": str(usuario.id_usuario)})
    id_usuario = usuario.id_usuario
    db.close()
    return id_usuario, token


def crear_contexto_cita() -> dict:
    """Crea cliente + profesional + veterinaria + mascota + cita para mensajeria."""
    id_cliente, token_cliente = create_user_and_token("cliente-msg@test.com")
    id_prof_usuario, token_prof = create_user_and_token("prof-msg@test.com", rol="profesional")
    db = TestingSessionLocal()
    vet = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Buenas Mascotas Clinic",
            direccion="Av. Principal 123",
            telefono="+56 9 1234 5678",
        ),
    )
    prof = create_profesional(
        db,
        ProfesionalCreate(
            id_veterinaria=vet.id_veterinaria,
            nombre_completo="Dra. Ana",
            especialidad="medicina general",
            numero_registro_profesional="REG-MSG-1",
        ),
    )
    prof.id_usuario = id_prof_usuario
    db.commit()
    mascota = create_mascota(
        db,
        id_cliente,
        MascotaCreate(
            nombre="Luna",
            especie="perro",
            raza="labrador",
            sexo="hembra",
            fecha_nacimiento=date(2021, 5, 1),
            peso_kg="15.00",
            color_mascota="dorado",
        ),
    )
    cita = create_cita(
        db,
        CitaVeterinariaCreate(
            id_mascota=mascota.id_mascota,
            id_profesional=prof.id_profesional,
            id_veterinaria=vet.id_veterinaria,
            fecha_cita=datetime.now(timezone.utc) + timedelta(days=2),
            motivo="Consulta",
        ),
    )
    ctx = {
        "id_cliente": id_cliente,
        "token_cliente": token_cliente,
        "id_prof": id_prof_usuario,
        "token_prof": token_prof,
        "id_vet": vet.id_veterinaria,
        "id_cita": cita.id_cita,
    }
    db.close()
    return ctx


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_rechaza_mensaje_sin_id_cita():
    reset_db()
    _, token_a = create_user_and_token("a-sin-cita@test.com")
    id_b, _ = create_user_and_token("b-sin-cita@test.com")

    response = client.post(
        "/mensajes",
        json={"id_usuario_destinatario": id_b, "contenido": "Spam sin cita"},
        headers=auth_header(token_a),
    )
    assert response.status_code == 422


def test_send_and_list_mensajes_for_current_user():
    reset_db()
    ctx = crear_contexto_cita()

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": ctx["id_prof"],
            "id_cita": ctx["id_cita"],
            "contenido": "Hola, ¿cómo estás?",
        },
        headers=auth_header(ctx["token_cliente"]),
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["contenido"] == "Hola, ¿cómo estás?"
    assert payload["id_usuario_remitente"] == ctx["id_cliente"]
    assert payload["id_usuario_destinatario"] == ctx["id_prof"]
    assert payload["leido"] is False

    listing = client.get("/mensajes", headers=auth_header(ctx["token_cliente"]))
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_get_conversacion_entre_dos_usuarios():
    reset_db()
    ctx = crear_contexto_cita()

    client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": ctx["id_prof"],
            "id_cita": ctx["id_cita"],
            "contenido": "Hola B",
        },
        headers=auth_header(ctx["token_cliente"]),
    )
    client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": ctx["id_cliente"],
            "id_cita": ctx["id_cita"],
            "contenido": "Hola A",
        },
        headers=auth_header(ctx["token_prof"]),
    )

    response = client.get(
        f"/mensajes/conversacion/{ctx['id_prof']}",
        headers=auth_header(ctx["token_cliente"]),
    )
    assert response.status_code == 200
    conversacion = response.json()
    assert len(conversacion) == 2
    assert conversacion[0]["contenido"] == "Hola B"
    assert conversacion[1]["contenido"] == "Hola A"


def test_marcar_mensaje_como_leido():
    reset_db()
    ctx = crear_contexto_cita()

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": ctx["id_prof"],
            "id_cita": ctx["id_cita"],
            "contenido": "Hola B",
        },
        headers=auth_header(ctx["token_cliente"]),
    )
    id_mensaje = response.json()["id_mensaje"]

    response = client.patch(
        f"/mensajes/{id_mensaje}/leido",
        headers=auth_header(ctx["token_prof"]),
    )
    assert response.status_code == 200
    assert response.json()["leido"] is True

    response = client.patch(
        f"/mensajes/{id_mensaje}/leido",
        headers=auth_header(ctx["token_cliente"]),
    )
    assert response.status_code == 403


def test_no_puede_acceder_a_mensaje_ajeno():
    reset_db()
    ctx = crear_contexto_cita()
    _, token_c = create_user_and_token("c@test.com")

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": ctx["id_prof"],
            "id_cita": ctx["id_cita"],
            "contenido": "Hola B",
        },
        headers=auth_header(ctx["token_cliente"]),
    )
    id_mensaje = response.json()["id_mensaje"]

    response = client.get(f"/mensajes/{id_mensaje}", headers=auth_header(token_c))
    assert response.status_code == 404
    assert response.json()["detail"] == "Mensaje no encontrado"


def test_rechaza_enviarse_mensaje_a_si_mismo():
    reset_db()
    ctx = crear_contexto_cita()

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": ctx["id_cliente"],
            "id_cita": ctx["id_cita"],
            "contenido": "Hola yo mismo",
        },
        headers=auth_header(ctx["token_cliente"]),
    )
    assert response.status_code == 400
    assert "ti mismo" in response.json()["detail"].lower()


def test_rechaza_destinatario_inexistente():
    reset_db()
    ctx = crear_contexto_cita()

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": 9999,
            "id_cita": ctx["id_cita"],
            "contenido": "Hola",
        },
        headers=auth_header(ctx["token_cliente"]),
    )
    assert response.status_code == 400
    assert "destinatario" in response.json()["detail"].lower()


def test_rechaza_veterinaria_inexistente_y_acepta_activa():
    reset_db()
    ctx = crear_contexto_cita()

    invalida = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": ctx["id_prof"],
            "id_cita": ctx["id_cita"],
            "id_veterinaria": 9999,
            "contenido": "Hola",
        },
        headers=auth_header(ctx["token_cliente"]),
    )
    assert invalida.status_code == 400
    assert "veterinaria" in invalida.json()["detail"].lower()

    valida = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": ctx["id_prof"],
            "id_cita": ctx["id_cita"],
            "id_veterinaria": ctx["id_vet"],
            "contenido": "Consulta sobre horarios",
        },
        headers=auth_header(ctx["token_cliente"]),
    )
    assert valida.status_code == 201
    assert valida.json()["id_veterinaria"] == ctx["id_vet"]


def test_rechaza_contenido_vacio():
    reset_db()
    ctx = crear_contexto_cita()

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": ctx["id_prof"],
            "id_cita": ctx["id_cita"],
            "contenido": "   ",
        },
        headers=auth_header(ctx["token_cliente"]),
    )
    assert response.status_code == 422
