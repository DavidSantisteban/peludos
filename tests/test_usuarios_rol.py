from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.usuario import create_usuario
from app.database import Base, get_db
from app.main import app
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


import pytest


@pytest.fixture(autouse=True)
def _override_db():
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.pop(get_db, None)


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def create_user_and_token(email: str, rol: str = "cliente") -> tuple[Usuario, str]:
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
    db.close()
    return usuario, token


def setup_function():
    reset_db()


def test_usuario_nuevo_siempre_es_cliente_por_defecto():
    usuario, _ = create_user_and_token("nuevo@test.com")
    assert usuario.rol == "cliente"


def test_cliente_no_puede_cambiar_rol_de_otro_usuario():
    _, token_cliente = create_user_and_token("cliente@test.com", rol="cliente")
    victima, _ = create_user_and_token("victima@test.com", rol="cliente")

    response = client.patch(
        f"/usuarios/{victima.id_usuario}/rol",
        json={"rol": "administrador"},
        headers={"Authorization": f"Bearer {token_cliente}"},
    )
    assert response.status_code == 403


def test_administrador_puede_promover_a_otro_usuario():
    _, token_admin = create_user_and_token("admin@test.com", rol="administrador")
    objetivo, _ = create_user_and_token("objetivo@test.com", rol="cliente")

    response = client.patch(
        f"/usuarios/{objetivo.id_usuario}/rol",
        json={"rol": "administrador"},
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert response.status_code == 200
    assert response.json()["rol"] == "administrador"


def test_administrador_puede_degradar_a_cliente():
    _, token_admin = create_user_and_token("admin2@test.com", rol="administrador")
    objetivo, _ = create_user_and_token("objetivo2@test.com", rol="administrador")

    response = client.patch(
        f"/usuarios/{objetivo.id_usuario}/rol",
        json={"rol": "cliente"},
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert response.status_code == 200
    assert response.json()["rol"] == "cliente"


def test_rol_invalido_es_rechazado():
    _, token_admin = create_user_and_token("admin3@test.com", rol="administrador")
    objetivo, _ = create_user_and_token("objetivo3@test.com", rol="cliente")

    response = client.patch(
        f"/usuarios/{objetivo.id_usuario}/rol",
        json={"rol": "veterinario"},
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert response.status_code == 422


def test_promover_usuario_inexistente_devuelve_404():
    _, token_admin = create_user_and_token("admin4@test.com", rol="administrador")

    response = client.patch(
        "/usuarios/9999/rol",
        json={"rol": "administrador"},
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert response.status_code == 404
