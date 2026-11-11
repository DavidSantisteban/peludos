import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.gestor_veterinaria import create_gestor
from app.crud.usuario import create_usuario
from app.database import Base, get_db
from app.main import app
from app.models.usuario import Usuario
from app.schemas.gestor_veterinaria import GestorVeterinariaCreate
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


def crear_ficha(id_veterinaria: int = 1) -> int:
    db = TestingSessionLocal()
    ficha = create_gestor(
        db,
        GestorVeterinariaCreate(
            id_veterinaria=id_veterinaria,
            nombre_completo="Rocio Encargada",
            telefono="+56 9 8765 4321",
        ),
    )
    id_ficha = ficha.id_gestor
    db.close()
    return id_ficha


def crear_veterinaria_activa() -> int:
    from app.models.veterinaria import Veterinaria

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
    return id_veterinaria


def test_admin_crea_cuenta_y_el_gestor_puede_iniciar_sesion():
    reset_db()
    _, token_admin = create_user_and_token("admin@test.com", rol="administrador")
    id_veterinaria = crear_veterinaria_activa()
    id_ficha = crear_ficha(id_veterinaria)

    response = client.post(
        f"/gestores-veterinaria/{id_ficha}/cuenta",
        json={"correo_electronico": "gestor10@test.com", "contrasena": "secret123"},
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert response.status_code == 201, response.json()
    ficha = response.json()
    assert ficha["id_usuario"] is not None

    login = client.post(
        "/auth/login",
        data={"username": "gestor10@test.com", "password": "secret123"},
    )
    assert login.status_code == 200, login.json()
    token_gestor = login.json()["access_token"]

    me = client.get("/gestores-veterinaria/me", headers={"Authorization": f"Bearer {token_gestor}"})
    assert me.status_code == 200
    assert me.json()["id_gestor"] == id_ficha
    assert me.json()["nombre_completo"] == "Rocio Encargada"


def test_cliente_no_puede_crear_cuentas_de_gestor():
    reset_db()
    _, token_cliente = create_user_and_token("cliente@test.com", rol="cliente")
    id_veterinaria = crear_veterinaria_activa()
    id_ficha = crear_ficha(id_veterinaria)

    response = client.post(
        f"/gestores-veterinaria/{id_ficha}/cuenta",
        json={"correo_electronico": "gestor11@test.com", "contrasena": "secret123"},
        headers={"Authorization": f"Bearer {token_cliente}"},
    )

    assert response.status_code == 403


def test_cuenta_duplicada_o_ya_vinculada_es_rechazada():
    reset_db()
    _, token_admin = create_user_and_token("admin@test.com", rol="administrador")
    id_veterinaria = crear_veterinaria_activa()
    id_ficha = crear_ficha(id_veterinaria)
    headers = {"Authorization": f"Bearer {token_admin}"}

    primera = client.post(
        f"/gestores-veterinaria/{id_ficha}/cuenta",
        json={"correo_electronico": "gestor12@test.com", "contrasena": "secret123"},
        headers=headers,
    )
    assert primera.status_code == 201

    duplicada = client.post(
        f"/gestores-veterinaria/{id_ficha}/cuenta",
        json={"correo_electronico": "gestor12b@test.com", "contrasena": "secret123"},
        headers=headers,
    )
    assert duplicada.status_code == 400
    assert "ya tiene una cuenta" in duplicada.json()["detail"]

    correo_repetido = client.post(
        f"/gestores-veterinaria/{id_ficha}/cuenta",
        json={"correo_electronico": "gestor12@test.com", "contrasena": "secret123"},
        headers=headers,
    )
    assert correo_repetido.status_code in (400, 422)


def test_contrasena_de_cuenta_validada():
    reset_db()
    _, token_admin = create_user_and_token("admin@test.com", rol="administrador")
    id_veterinaria = crear_veterinaria_activa()
    id_ficha = crear_ficha(id_veterinaria)

    response = client.post(
        f"/gestores-veterinaria/{id_ficha}/cuenta",
        json={"correo_electronico": "gestor13@test.com", "contrasena": "corta"},
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert response.status_code == 422


def test_gestor_sin_ficha_obtiene_404_en_me():
    reset_db()
    # cuenta con rol gestor pero sin ficha vinculada (dato sucio o borrado)
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Huerfano",
            correo_electronico="gestor14@test.com",
            contrasena="secret123",
        ),
    )
    usuario.rol = "gestor"
    db.commit()
    db.refresh(usuario)
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()

    me = client.get("/gestores-veterinaria/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 404
