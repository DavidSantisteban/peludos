import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.usuario import create_usuario
from app.database import Base, get_db
from app.main import app
from app.models.usuario import Usuario
from app.models.veterinaria import Veterinaria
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


client = TestClient(app)


@pytest.fixture(autouse=True)
def set_db_override():
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def create_user_and_token(email: str = "usuario@test.com") -> tuple[Usuario, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Usuario Test",
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    id_usuario = usuario.id_usuario
    db.close()
    return id_usuario, token


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_send_and_list_mensajes_for_current_user():
    reset_db()
    id_remitente, token_remitente = create_user_and_token("remitente@test.com")
    id_destinatario, _ = create_user_and_token("destinatario@test.com")

    response = client.post(
        "/mensajes",
        json={"id_usuario_destinatario": id_destinatario, "contenido": "Hola, ¿cómo estás?"},
        headers=auth_header(token_remitente),
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["contenido"] == "Hola, ¿cómo estás?"
    assert payload["id_usuario_remitente"] == id_remitente
    assert payload["id_usuario_destinatario"] == id_destinatario
    assert payload["leido"] is False

    listing = client.get("/mensajes", headers=auth_header(token_remitente))
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_get_conversacion_entre_dos_usuarios():
    reset_db()
    id_a, token_a = create_user_and_token("a@test.com")
    id_b, token_b = create_user_and_token("b@test.com")

    client.post(
        "/mensajes",
        json={"id_usuario_destinatario": id_b, "contenido": "Hola B"},
        headers=auth_header(token_a),
    )
    client.post(
        "/mensajes",
        json={"id_usuario_destinatario": id_a, "contenido": "Hola A"},
        headers=auth_header(token_b),
    )

    response = client.get(
        f"/mensajes/conversacion/{id_b}",
        headers=auth_header(token_a),
    )
    assert response.status_code == 200
    conversacion = response.json()
    assert len(conversacion) == 2
    assert conversacion[0]["contenido"] == "Hola B"
    assert conversacion[1]["contenido"] == "Hola A"


def test_marcar_mensaje_como_leido():
    reset_db()
    id_a, token_a = create_user_and_token("a@test.com")
    id_b, token_b = create_user_and_token("b@test.com")

    response = client.post(
        "/mensajes",
        json={"id_usuario_destinatario": id_b, "contenido": "Hola B"},
        headers=auth_header(token_a),
    )
    id_mensaje = response.json()["id_mensaje"]

    response = client.patch(
        f"/mensajes/{id_mensaje}/leido",
        headers=auth_header(token_b),
    )
    assert response.status_code == 200
    assert response.json()["leido"] is True

    response = client.patch(
        f"/mensajes/{id_mensaje}/leido",
        headers=auth_header(token_a),
    )
    assert response.status_code == 403


def test_no_puede_acceder_a_mensaje_ajeno():
    reset_db()
    id_a, token_a = create_user_and_token("a@test.com")
    id_b, token_b = create_user_and_token("b@test.com")
    _, token_c = create_user_and_token("c@test.com")

    response = client.post(
        "/mensajes",
        json={"id_usuario_destinatario": id_b, "contenido": "Hola B"},
        headers=auth_header(token_a),
    )
    id_mensaje = response.json()["id_mensaje"]

    response = client.get(f"/mensajes/{id_mensaje}", headers=auth_header(token_c))
    assert response.status_code == 404
    assert response.json()["detail"] == "Mensaje no encontrado"


def test_rechaza_enviarse_mensaje_a_si_mismo():
    reset_db()
    id_a, token_a = create_user_and_token("a@test.com")

    response = client.post(
        "/mensajes",
        json={"id_usuario_destinatario": id_a, "contenido": "Hola yo mismo"},
        headers=auth_header(token_a),
    )
    assert response.status_code == 400
    assert "ti mismo" in response.json()["detail"].lower()


def test_rechaza_destinatario_inexistente():
    reset_db()
    id_a, token_a = create_user_and_token("a@test.com")

    response = client.post(
        "/mensajes",
        json={"id_usuario_destinatario": 9999, "contenido": "Hola"},
        headers=auth_header(token_a),
    )
    assert response.status_code == 400
    assert "destinatario" in response.json()["detail"].lower()


def test_rechaza_veterinaria_inexistente():
    reset_db()
    id_a, token_a = create_user_and_token("a@test.com")
    id_b, _ = create_user_and_token("b@test.com")

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": id_b,
            "id_veterinaria": 9999,
            "contenido": "Hola",
        },
        headers=auth_header(token_a),
    )
    assert response.status_code == 400
    assert "veterinaria" in response.json()["detail"].lower()


def test_acepta_veterinaria_activa():
    reset_db()
    id_a, token_a = create_user_and_token("a@test.com")
    id_b, _ = create_user_and_token("b@test.com")
    db = TestingSessionLocal()
    veterinaria = Veterinaria(
        nombre_comercial="Buenas Mascotas Clinic",
        direccion="Av. Principal 123",
        telefono="+56 9 1234 5678",
    )
    db.add(veterinaria)
    db.commit()
    db.refresh(veterinaria)
    id_veterinaria = veterinaria.id_veterinaria
    db.close()

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": id_b,
            "id_veterinaria": id_veterinaria,
            "contenido": "Consulta sobre horarios",
        },
        headers=auth_header(token_a),
    )
    assert response.status_code == 201
    assert response.json()["id_veterinaria"] == id_veterinaria


def test_rechaza_contenido_vacio():
    reset_db()
    id_a, token_a = create_user_and_token("a@test.com")
    id_b, _ = create_user_and_token("b@test.com")

    response = client.post(
        "/mensajes",
        json={"id_usuario_destinatario": id_b, "contenido": "   "},
        headers=auth_header(token_a),
    )
    assert response.status_code == 422
