from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.usuario import create_usuario
from app.database import Base, get_db
from app.main import app
from app.models.veterinaria import Veterinaria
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


def payload_veterinaria_valida(**kwargs) -> dict:
    datos = {
        "nombre_comercial": "buenas mascotas clinic",
        "direccion": "Av. Principal 123",
        "telefono": "+56 9 1234 5678",
        "correo_electronico": "contacto@buenasmascotas.cl",
        "horario_atencion": "Lunes a domingo 09:00 - 18:00",
        "latitud": "-33.456789",
        "longitud": "-70.654321",
        "calificacion_promedio": "4.80",
    }
    datos.update(kwargs)
    return datos


def test_create_and_list_veterinarias_for_current_user():
    reset_db()
    _, token = create_user_and_token(rol="administrador")

    response = client.post(
        "/veterinarias",
        json=payload_veterinaria_valida(),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["nombre_comercial"] == "Buenas Mascotas Clinic"
    assert payload["direccion"] == "Av. Principal 123"
    assert payload["telefono"] == "+56 9 1234 5678"
    assert payload["correo_electronico"] == "contacto@buenasmascotas.cl"
    assert float(payload["calificacion_promedio"]) == 4.8
    assert payload["activo"] is True

    listing = client.get(
        "/veterinarias",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_update_and_soft_delete_veterinaria():
    reset_db()
    _, token = create_user_and_token(rol="administrador")

    response = client.post(
        "/veterinarias",
        json=payload_veterinaria_valida(nombre_comercial="vet hogar"),
        headers={"Authorization": f"Bearer {token}"},
    )
    veterinaria_id = response.json()["id_veterinaria"]

    response = client.patch(
        f"/veterinarias/{veterinaria_id}",
        json={"nombre_comercial": "      vet del barrio   ", "calificacion_promedio": "4.90"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["nombre_comercial"] == "Vet Del Barrio"
    assert float(response.json()["calificacion_promedio"]) == 4.9

    response = client.delete(
        f"/veterinarias/{veterinaria_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["activo"] is False

    response = client.get(
        f"/veterinarias/{veterinaria_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Veterinaria no encontrada"


def test_rechaza_campos_requeridos_faltantes():
    reset_db()
    _, token = create_user_and_token(rol="administrador")

    campos_requeridos = ["nombre_comercial", "direccion", "telefono"]
    for campo in campos_requeridos:
        invalido = payload_veterinaria_valida()
        del invalido[campo]
        response = client.post(
            "/veterinarias",
            json=invalido,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422


def test_rechaza_latitud_y_longitud_fuera_de_rango():
    reset_db()
    _, token = create_user_and_token(rol="administrador")

    response = client.post(
        "/veterinarias",
        json=payload_veterinaria_valida(latitud="-91", longitud="-70.654321"),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422

    response = client.post(
        "/veterinarias",
        json=payload_veterinaria_valida(latitud="-33.456789", longitud="181"),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422


def test_rechaza_calificacion_fuera_de_rango():
    reset_db()
    _, token = create_user_and_token(rol="administrador")

    response = client.post(
        "/veterinarias",
        json=payload_veterinaria_valida(calificacion_promedio="5.1"),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422

    response = client.post(
        "/veterinarias",
        json=payload_veterinaria_valida(calificacion_promedio="-0.1"),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422


def test_cliente_no_puede_crear_veterinaria():
    reset_db()
    _, token_cliente = create_user_and_token(rol="cliente")

    response = client.post(
        "/veterinarias",
        json=payload_veterinaria_valida(),
        headers={"Authorization": f"Bearer {token_cliente}"},
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "No tienes permisos para realizar esta acción"


def test_rol_veterinario_ya_no_existe_y_no_puede_crear_veterinaria():
    """El rol 'veterinario' no es un rol válido del sistema.

    Quien atiende en una clínica es un 'profesional' (tabla aparte), no un nivel
    de acceso. Un usuario con ese valor de rol legado debe ser tratado igual
    que cualquier rol no autorizado: 403.
    """
    reset_db()
    _, token_veterinario = create_user_and_token(rol="veterinario")

    response = client.post(
        "/veterinarias",
        json=payload_veterinaria_valida(),
        headers={"Authorization": f"Bearer {token_veterinario}"},
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "No tienes permisos para realizar esta acción"


def test_administrador_puede_crear_veterinaria():
    reset_db()
    _, token_admin = create_user_and_token(rol="administrador")

    response = client.post(
        "/veterinarias",
        json=payload_veterinaria_valida(),
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert response.status_code == 201


def test_solo_administrador_puede_actualizar_y_desactivar_veterinaria():
    reset_db()
    _, token_admin = create_user_and_token("admin@test.com", rol="administrador")
    _, token_cliente = create_user_and_token("cliente@test.com", rol="cliente")
    _, token_veterinario = create_user_and_token("vet@test.com", rol="veterinario")

    response = client.post(
        "/veterinarias",
        json=payload_veterinaria_valida(),
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    veterinaria_id = response.json()["id_veterinaria"]

    for token_no_autorizado in (token_cliente, token_veterinario):
        response = client.patch(
            f"/veterinarias/{veterinaria_id}",
            json={"nombre_comercial": "otro nombre"},
            headers={"Authorization": f"Bearer {token_no_autorizado}"},
        )
        assert response.status_code == 403

        response = client.delete(
            f"/veterinarias/{veterinaria_id}",
            headers={"Authorization": f"Bearer {token_no_autorizado}"},
        )
        assert response.status_code == 403

    response = client.patch(
        f"/veterinarias/{veterinaria_id}",
        json={"nombre_comercial": "nombre actualizado"},
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert response.status_code == 200
    assert response.json()["nombre_comercial"] == "Nombre Actualizado"

    response = client.delete(
        f"/veterinarias/{veterinaria_id}",
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert response.status_code == 200
    assert response.json()["activo"] is False


def test_cliente_si_puede_listar_y_ver_detalle_de_veterinaria():
    reset_db()
    _, token_admin = create_user_and_token("admin@test.com", rol="administrador")
    _, token_cliente = create_user_and_token("cliente@test.com", rol="cliente")

    response = client.post(
        "/veterinarias",
        json=payload_veterinaria_valida(),
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    veterinaria_id = response.json()["id_veterinaria"]

    listing = client.get(
        "/veterinarias",
        headers={"Authorization": f"Bearer {token_cliente}"},
    )
    assert listing.status_code == 200
    assert len(listing.json()) == 1

    detail = client.get(
        f"/veterinarias/{veterinaria_id}",
        headers={"Authorization": f"Bearer {token_cliente}"},
    )
    assert detail.status_code == 200
