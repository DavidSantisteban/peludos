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


def payload_gestor_valido(id_veterinaria: int, **kwargs) -> dict:
    datos = {
        "id_veterinaria": id_veterinaria,
        "nombre_completo": "rocio encargada",
        "telefono": "+56 9 8765 4321",
        "correo_electronico": "recepcion@buenasmascotas.cl",
    }
    datos.update(kwargs)
    return datos


def test_admin_crea_ficha_de_gestor():
    reset_db()
    _, token_admin = create_user_and_token("admin@test.com", rol="administrador")
    id_veterinaria = crear_veterinaria_activa()

    response = client.post(
        "/gestores-veterinaria",
        json=payload_gestor_valido(id_veterinaria),
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert response.status_code == 201, response.json()
    ficha = response.json()
    assert ficha["nombre_completo"] == "Rocio Encargada"
    assert ficha["id_veterinaria"] == id_veterinaria
    assert ficha["activo"] is True
    assert ficha["id_usuario"] is None


def test_cliente_no_puede_crear_fichas():
    reset_db()
    _, token_cliente = create_user_and_token("cliente@test.com", rol="cliente")
    id_veterinaria = crear_veterinaria_activa()

    response = client.post(
        "/gestores-veterinaria",
        json=payload_gestor_valido(id_veterinaria),
        headers={"Authorization": f"Bearer {token_cliente}"},
    )

    assert response.status_code == 403


def test_ficha_sin_veterinaria_activa_es_rechazada():
    reset_db()
    _, token_admin = create_user_and_token("admin@test.com", rol="administrador")

    response = client.post(
        "/gestores-veterinaria",
        json=payload_gestor_valido(9999),
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert response.status_code == 400


def test_listado_de_gestores_y_por_veterinaria():
    reset_db()
    _, token_admin = create_user_and_token("admin@test.com", rol="administrador")
    id_veterinaria = crear_veterinaria_activa()
    client.post(
        "/gestores-veterinaria",
        json=payload_gestor_valido(id_veterinaria),
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    listado = client.get(
        "/gestores-veterinaria", headers={"Authorization": f"Bearer {token_admin}"}
    )
    por_veterinaria = client.get(
        f"/gestores-veterinaria/veterinaria/{id_veterinaria}",
        headers={"Authorization": f"Bearer {token_admin}"},
    )

    assert listado.status_code == 200
    assert len(listado.json()) == 1
    assert listado.json()[0]["nombre_completo"] == "Rocio Encargada"
    assert por_veterinaria.status_code == 200
    assert len(por_veterinaria.json()) == 1


def test_admin_actualiza_y_desactiva_ficha():
    reset_db()
    _, token_admin = create_user_and_token("admin@test.com", rol="administrador")
    id_veterinaria = crear_veterinaria_activa()
    ficha = client.post(
        "/gestores-veterinaria",
        json=payload_gestor_valido(id_veterinaria),
        headers={"Authorization": f"Bearer {token_admin}"},
    ).json()

    actualizada = client.patch(
        f"/gestores-veterinaria/{ficha['id_gestor']}",
        json={"telefono": "+56 9 1111 2222"},
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert actualizada.status_code == 200
    assert actualizada.json()["telefono"] == "+56 9 1111 2222"

    desactivada = client.delete(
        f"/gestores-veterinaria/{ficha['id_gestor']}",
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert desactivada.status_code == 200
    assert desactivada.json()["activo"] is False
    # ya no aparece en el listado de activos
    listado = client.get(
        "/gestores-veterinaria", headers={"Authorization": f"Bearer {token_admin}"}
    )
    assert len(listado.json()) == 0


def test_cliente_no_puede_listar_ni_ver_detalle_de_gestores():
    reset_db()
    _, token_admin = create_user_and_token("admin-g@test.com", rol="administrador")
    _, token_cliente = create_user_and_token("cliente-g@test.com", rol="cliente")
    id_veterinaria = crear_veterinaria_activa()
    ficha = client.post(
        "/gestores-veterinaria",
        json=payload_gestor_valido(id_veterinaria),
        headers={"Authorization": f"Bearer {token_admin}"},
    ).json()

    assert (
        client.get(
            "/gestores-veterinaria",
            headers={"Authorization": f"Bearer {token_cliente}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/gestores-veterinaria/veterinaria/{id_veterinaria}",
            headers={"Authorization": f"Bearer {token_cliente}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/gestores-veterinaria/{ficha['id_gestor']}",
            headers={"Authorization": f"Bearer {token_cliente}"},
        ).status_code
        == 403
    )
