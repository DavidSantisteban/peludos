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


def create_user_and_token(email: str = "dueno@test.com", rol: str = "cliente") -> tuple[Usuario, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Dueño Test",
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    if rol != "cliente":
        usuario.rol = rol
        db.commit()
        db.refresh(usuario)
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return usuario, token


def crear_veterinaria_activa() -> int:
    db = TestingSessionLocal()
    veterinaria = Veterinaria(
        nombre_comercial="Buenas Mascotas Clinic",
        direccion="Av. Principal 123",
        telefono="+56 9 1234 5678",
        correo_electronico="contacto@buenasmascotas.cl",
    )
    db.add(veterinaria)
    db.commit()
    db.refresh(veterinaria)
    id_veterinaria = veterinaria.id_veterinaria
    db.close()
    return id_veterinaria


def payload_profesional_valido(id_veterinaria: int, **kwargs) -> dict:
    datos = {
        "id_veterinaria": id_veterinaria,
        "nombre_completo": "juan perez",
        "especialidad": "cirugia general",
        "numero_registro_profesional": "REG-12345",
        "telefono": "+56 9 8765 4321",
        "correo_electronico": "juan.perez@buenasmascotas.cl",
    }
    datos.update(kwargs)
    return datos


def test_create_and_list_profesionales_for_current_user():
    reset_db()
    _, token = create_user_and_token(rol="administrador")
    id_veterinaria = crear_veterinaria_activa()

    response = client.post(
        "/profesionales",
        json=payload_profesional_valido(id_veterinaria),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["nombre_completo"] == "Juan Perez"
    assert payload["especialidad"] == "Cirugia General"
    assert payload["numero_registro_profesional"] == "REG-12345"
    assert payload["correo_electronico"] == "juan.perez@buenasmascotas.cl"
    assert payload["id_veterinaria"] == id_veterinaria
    assert payload["activo"] is True

    listing = client.get(
        "/profesionales",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_list_profesionales_by_veterinaria():
    reset_db()
    _, token = create_user_and_token(rol="administrador")
    id_veterinaria = crear_veterinaria_activa()
    otra_veterinaria = crear_veterinaria_activa()

    client.post(
        "/profesionales",
        json=payload_profesional_valido(id_veterinaria),
        headers={"Authorization": f"Bearer {token}"},
    )
    client.post(
        "/profesionales",
        json=payload_profesional_valido(otra_veterinaria, numero_registro_profesional="REG-99999"),
        headers={"Authorization": f"Bearer {token}"},
    )

    response = client.get(
        f"/profesionales/veterinaria/{id_veterinaria}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id_veterinaria"] == id_veterinaria


def test_update_and_soft_delete_profesional():
    reset_db()
    _, token = create_user_and_token(rol="administrador")
    id_veterinaria = crear_veterinaria_activa()

    response = client.post(
        "/profesionales",
        json=payload_profesional_valido(id_veterinaria),
        headers={"Authorization": f"Bearer {token}"},
    )
    profesional_id = response.json()["id_profesional"]

    response = client.patch(
        f"/profesionales/{profesional_id}",
        json={"nombre_completo": "   juan carlos perez   ", "especialidad": "dermatologia"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["nombre_completo"] == "Juan Carlos Perez"
    assert response.json()["especialidad"] == "Dermatologia"

    response = client.delete(
        f"/profesionales/{profesional_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["activo"] is False

    response = client.get(
        f"/profesionales/{profesional_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Profesional no encontrado"


def test_rechaza_campos_requeridos_faltantes():
    reset_db()
    _, token = create_user_and_token(rol="administrador")
    id_veterinaria = crear_veterinaria_activa()

    campos_requeridos = [
        "id_veterinaria",
        "nombre_completo",
        "especialidad",
        "numero_registro_profesional",
    ]
    for campo in campos_requeridos:
        invalido = payload_profesional_valido(id_veterinaria)
        del invalido[campo]
        response = client.post(
            "/profesionales",
            json=invalido,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422


def test_rechaza_veterinaria_inexistente_o_inactiva():
    reset_db()
    _, token = create_user_and_token(rol="administrador")

    response = client.post(
        "/profesionales",
        json=payload_profesional_valido(9999),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
    assert "veterinaria" in response.json()["detail"].lower()


def test_cliente_no_puede_crear_profesional():
    reset_db()
    _, token_cliente = create_user_and_token(rol="cliente")
    id_veterinaria = crear_veterinaria_activa()

    response = client.post(
        "/profesionales",
        json=payload_profesional_valido(id_veterinaria),
        headers={"Authorization": f"Bearer {token_cliente}"},
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "No tienes permisos para realizar esta acción"


def test_solo_administrador_puede_actualizar_y_desactivar_profesional():
    reset_db()
    _, token_admin = create_user_and_token("admin@test.com", rol="administrador")
    _, token_cliente = create_user_and_token("cliente@test.com", rol="cliente")
    id_veterinaria = crear_veterinaria_activa()

    response = client.post(
        "/profesionales",
        json=payload_profesional_valido(id_veterinaria),
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    profesional_id = response.json()["id_profesional"]

    response = client.patch(
        f"/profesionales/{profesional_id}",
        json={"especialidad": "cardiologia"},
        headers={"Authorization": f"Bearer {token_cliente}"},
    )
    assert response.status_code == 403

    response = client.delete(
        f"/profesionales/{profesional_id}",
        headers={"Authorization": f"Bearer {token_cliente}"},
    )
    assert response.status_code == 403
