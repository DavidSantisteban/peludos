from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import pytest

from app.core.security import create_access_token
from app.crud.usuario import create_usuario
from app.database import Base, get_db
from app.main import app
from app.models.usuario import Usuario
from app.schemas.usuario import UsuarioCreate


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
def _override_db():
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.pop(get_db, None)


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    _GESTOR_TOKENS.clear()


def create_user(email: str, rol: str = "cliente") -> tuple[Usuario, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo=email.split("@")[0],
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    usuario.rol = rol
    db.commit()
    db.refresh(usuario)
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return usuario, token


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_admin_lista_usuarios_paginados():
    reset_db()
    _, token_admin = create_user("admin@test.com", rol="administrador")
    create_user("cliente1@test.com")
    create_user("cliente2@test.com")

    response = client.get("/usuarios", headers=auth(token_admin))
    assert response.status_code == 200, response.json()
    correos = [u["correo_electronico"] for u in response.json()]
    assert "admin@test.com" in correos
    assert "cliente1@test.com" in correos
    assert "cliente2@test.com" in correos

    paginada = client.get(
        "/usuarios", params={"skip": 1, "limit": 2}, headers=auth(token_admin)
    )
    assert paginada.status_code == 200
    assert len(paginada.json()) == 2
    # el orden es por id: el primero de la pagina 2 no es el admin (id 1)
    assert paginada.json()[0]["id_usuario"] != 1

    por_rol = client.get(
        "/usuarios", params={"rol": "administrador"}, headers=auth(token_admin)
    )
    assert por_rol.status_code == 200
    assert [u["rol"] for u in por_rol.json()] == ["administrador"]

    por_activo = client.get(
        "/usuarios", params={"activo": True}, headers=auth(token_admin)
    )
    assert por_activo.status_code == 200
    assert all(u["activo"] for u in por_activo.json())

    rol_invalido = client.get(
        "/usuarios", params={"rol": "veterinario"}, headers=auth(token_admin)
    )
    assert rol_invalido.status_code == 400


def test_cliente_no_puede_listar_usuarios():
    reset_db()
    _, token_cliente = create_user("cliente@test.com")

    response = client.get("/usuarios", headers=auth(token_cliente))
    assert response.status_code == 403


def test_admin_no_puede_desactivarse_a_si_mismo():
    reset_db()
    admin, token_admin = create_user("admin@test.com", rol="administrador")

    response = client.patch(
        f"/usuarios/{admin.id_usuario}/activo",
        json={"activo": False},
        headers=auth(token_admin),
    )
    assert response.status_code == 400
    assert "propia cuenta" in response.json()["detail"]


def test_ultimo_admin_activo_no_pierde_su_rol():
    reset_db()
    admin, token_admin = create_user("admin@test.com", rol="administrador")
    otro_admin, _ = create_user("otro-admin@test.com", rol="administrador")

    # el primero se puede desactivar
    response = client.patch(
        f"/usuarios/{otro_admin.id_usuario}/activo",
        json={"activo": False},
        headers=auth(token_admin),
    )
    assert response.status_code == 200, response.json()

    # pero al ultimo admin activo no se le puede quitar el rol
    response = client.patch(
        f"/usuarios/{admin.id_usuario}/rol",
        json={"rol": "cliente"},
        headers=auth(token_admin),
    )
    assert response.status_code == 400
    assert "último administrador" in response.json()["detail"]

    # reaparece el otro admin y ahora si se puede quitar el rol
    reactivar = client.patch(
        f"/usuarios/{otro_admin.id_usuario}/activo",
        json={"activo": True},
        headers=auth(token_admin),
    )
    assert reactivar.status_code == 200
    response = client.patch(
        f"/usuarios/{admin.id_usuario}/rol",
        json={"rol": "cliente"},
        headers=auth(token_admin),
    )
    assert response.status_code == 200
    assert response.json()["rol"] == "cliente"

    # ...y el admin (ahora cliente) no puede hacer mas gestiones
    assert (
        client.get("/usuarios", headers=auth(token_admin)).status_code == 403
    )


def test_desactivar_y_reactivar_usuario():
    reset_db()
    _, token_admin = create_user("admin@test.com", rol="administrador")
    cliente, _ = create_user("cliente@test.com")

    desactivado = client.patch(
        f"/usuarios/{cliente.id_usuario}/activo",
        json={"activo": False},
        headers=auth(token_admin),
    )
    assert desactivado.status_code == 200
    assert desactivado.json()["activo"] is False

    # el login queda bloqueado mientras la cuenta esta inactiva
    login = client.post(
        "/auth/login",
        data={"username": "cliente@test.com", "password": "secret123"},
    )
    assert login.status_code == 403

    reactivado = client.patch(
        f"/usuarios/{cliente.id_usuario}/activo",
        json={"activo": True},
        headers=auth(token_admin),
    )
    assert reactivado.status_code == 200
    assert reactivado.json()["activo"] is True

    login = client.post(
        "/auth/login",
        data={"username": "cliente@test.com", "password": "secret123"},
    )
    assert login.status_code == 200


def test_desactivar_uso_de_profesional_sincroniza_la_ficha():
    """Desactivar la cuenta de un profesional inactiva tambien su ficha."""
    reset_db()
    _, token_admin = create_user("admin@test.com", rol="administrador")
    id_vet, id_prof = crear_ficha_profesional()
    cliente_id, token_prof = crear_cuenta_profesional_y_login(id_prof)

    response = client.patch(
        f"/usuarios/{cliente_id}/activo",
        json={"activo": False},
        headers=auth(token_admin),
    )
    assert response.status_code == 200

    # la ficha queda inactiva: no aparece en el listado publico
    fichas = client.get("/profesionales", headers=auth(token_admin))
    assert fichas.status_code == 200, fichas.json()
    assert id_prof not in [p["id_profesional"] for p in fichas.json()]

    # el login queda bloqueado con la cuenta desactivada
    login = client.post(
        "/auth/login",
        data={"username": "prof-admin@test.com", "password": "secret123"},
    )
    assert login.status_code == 403

    # reactivar la cuenta vuelve a activar la ficha
    reactivar = client.patch(
        f"/usuarios/{cliente_id}/activo",
        json={"activo": True},
        headers=auth(token_admin),
    )
    assert reactivar.status_code == 200
    fichas = client.get("/profesionales", headers=auth(token_admin))
    assert id_prof in [p["id_profesional"] for p in fichas.json()]


_GESTOR_TOKENS: dict[int, str] = {}


def token_gestor_de_profesional(id_profesional: int) -> str:
    """Cuenta gestor de la veterinaria del profesional.

    Desde F3 quien crea cuentas de personal es el gestor de la clinica,
    no el admin del sistema. Memoizada por ficha.
    """
    if id_profesional in _GESTOR_TOKENS:
        return _GESTOR_TOKENS[id_profesional]
    db = TestingSessionLocal()
    from app.crud.gestor_veterinaria import create_gestor
    from app.crud.profesional import get_profesional_by_id
    from app.schemas.gestor_veterinaria import GestorVeterinariaCreate

    prof = get_profesional_by_id(db, id_profesional)
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Rocio Encargada",
            correo_electronico=f"gestor-ficha-{id_profesional}@test.com",
            contrasena="secret123",
        ),
    )
    usuario.rol = "gestor"
    db.flush()
    ficha = create_gestor(
        db,
        GestorVeterinariaCreate(
            id_veterinaria=prof.id_veterinaria,
            nombre_completo="Rocio Encargada",
        ),
    )
    ficha.id_usuario = usuario.id_usuario
    db.commit()
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    _GESTOR_TOKENS[id_profesional] = token
    return token


def crear_ficha_profesional() -> tuple[int, int]:
    from app.crud.profesional import create_profesional
    from app.crud.veterinaria import create_veterinaria
    from app.schemas.profesional import ProfesionalCreate
    from app.schemas.veterinaria import VeterinariaCreate

    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Admin",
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
            numero_registro_profesional="REG-500",
        ),
    )
    ids = (veterinaria.id_veterinaria, profesional.id_profesional)
    db.close()
    return ids


def crear_cuenta_profesional_y_login(id_prof: int) -> tuple[int, str]:
    """La cuenta la crea el gestor de la clinica (desde F3 no el admin)."""
    response = client.post(
        f"/profesionales/{id_prof}/cuenta",
        json={
            "correo_electronico": "prof-admin@test.com",
            "contrasena": "secret123",
        },
        headers=auth(token_gestor_de_profesional(id_prof)),
    )
    assert response.status_code == 201, response.json()
    id_usuario = response.json()["id_usuario"]

    login = client.post(
        "/auth/login",
        data={"username": "prof-admin@test.com", "password": "secret123"},
    )
    assert login.status_code == 200
    return id_usuario, login.json()["access_token"]


def test_desactivar_y_reactivar_gestor_sincroniza_ficha():
    reset_db()
    _, token_admin = create_user("admin-gestor-sync@test.com", rol="administrador")
    id_vet, _ = crear_ficha_profesional()

    ficha = client.post(
        "/gestores-veterinaria",
        json={"id_veterinaria": id_vet, "nombre_completo": "Rocio Sync"},
        headers=auth(token_admin),
    )
    assert ficha.status_code == 201
    id_gestor = ficha.json()["id_gestor"]

    cuenta = client.post(
        f"/gestores-veterinaria/{id_gestor}/cuenta",
        json={
            "correo_electronico": "gestor-sync@test.com",
            "contrasena": "secret123",
        },
        headers=auth(token_admin),
    )
    assert cuenta.status_code == 201
    id_usuario_gestor = cuenta.json()["id_usuario"]

    # Desactivar usuario desactiva tambien la ficha de gestor
    assert (
        client.patch(
            f"/usuarios/{id_usuario_gestor}/activo",
            json={"activo": False},
            headers=auth(token_admin),
        ).status_code
        == 200
    )
    assert (
        id_gestor
        not in [
            g["id_gestor"]
            for g in client.get("/gestores-veterinaria", headers=auth(token_admin)).json()
        ]
    )

    # Reactivar usuario vuelve a activar la ficha de gestor
    assert (
        client.patch(
            f"/usuarios/{id_usuario_gestor}/activo",
            json={"activo": True},
            headers=auth(token_admin),
        ).status_code
        == 200
    )
    assert (
        id_gestor
        in [
            g["id_gestor"]
            for g in client.get("/gestores-veterinaria", headers=auth(token_admin)).json()
        ]
    )


def test_ultimo_admin_no_puede_desactivarse_por_delete_me():
    reset_db()
    _, token_admin = create_user("unico-admin@test.com", rol="administrador")

    resp = client.delete("/usuarios/me", headers=auth(token_admin))
    assert resp.status_code == 400
    assert "último administrador" in resp.json()["detail"]


def test_no_puede_cambiar_rol_manual_con_ficha_laboral_activa():
    reset_db()
    _, token_admin = create_user("admin-rol-ficha@test.com", rol="administrador")
    _, id_prof = crear_ficha_profesional()
    id_usuario_prof, _ = crear_cuenta_profesional_y_login(id_prof)

    resp = client.patch(
        f"/usuarios/{id_usuario_prof}/rol",
        json={"rol": "cliente"},
        headers=auth(token_admin),
    )
    assert resp.status_code == 400


def test_registro_valida_contrasena_y_longitudes_y_jwt_sub_invalido_da_401():
    reset_db()
    corta = client.post(
        "/auth/register",
        json={
            "nombre_completo": "Ana",
            "correo_electronico": "corta@test.com",
            "contrasena": "123",
        },
    )
    assert corta.status_code == 422

    largo = client.post(
        "/auth/register",
        json={
            "nombre_completo": "A" * 101,
            "correo_electronico": "largo@test.com",
            "contrasena": "secret123",
        },
    )
    assert largo.status_code == 422

    token_malo = create_access_token({"sub": "no-numerico"})
    resp = client.get("/usuarios/me", headers=auth(token_malo))
    assert resp.status_code == 401
