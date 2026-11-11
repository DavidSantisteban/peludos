from datetime import datetime, timedelta, date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token, verify_password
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


_GESTOR_TOKENS: dict[int, str] = {}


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


def crear_ficha() -> tuple[int, int, int]:
    """Veterinaria activa + ficha de profesional con mascota y cita de un cliente.

    Devuelve (id_profesional, id_veterinaria, id_cita).
    """
    db = TestingSessionLocal()
    cliente = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Cliente Cita",
            correo_electronico="cliente-ficha@test.com",
            contrasena="secret123",
        ),
    )
    id_cliente = cliente.id_usuario
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Portal",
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
            numero_registro_profesional="REG-400",
        ),
    )
    mascota = create_mascota(
        db,
        id_cliente,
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
            id_profesional=profesional.id_profesional,
            id_veterinaria=veterinaria.id_veterinaria,
            fecha_cita=datetime.now() + timedelta(days=3),
            motivo="control general",
        ),
    )
    ids = (
        profesional.id_profesional,
        veterinaria.id_veterinaria,
        cita.id_cita,
    )
    db.close()
    return ids


def login(correo: str) -> str:
    login = client.post(
        "/auth/login",
        data={"username": correo, "password": "secret123"},
    )
    assert login.status_code == 200, login.json()
    return login.json()["access_token"]


def token_gestor_de_profesional(id_profesional: int) -> str:
    """Cuenta gestor de la veterinaria del profesional.

    Desde F3, quien crea cuentas de personal es el gestor de la
    clinica, no el admin del sistema. Memoizada por ficha: varias
    cuentas para el mismo profesional comparten el mismo gestor.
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


def crear_cuenta(token: str | None, id_profesional: int, correo: str):
    """Crea la cuenta del profesional. token=None usa al gestor de la
    veterinaria del profesional (el caso normal desde F3)."""
    headers = auth(token) if token is not None else auth(
        token_gestor_de_profesional(id_profesional)
    )
    return client.post(
        f"/profesionales/{id_profesional}/cuenta",
        json={"correo_electronico": correo, "contrasena": "secret123"},
        headers=headers,
    )


def test_gestor_crea_cuenta_y_el_profesional_puede_iniciar_sesion():
    reset_db()
    id_prof, _, _ = crear_ficha()

    response = crear_cuenta(None, id_prof, "prof@test.com")
    assert response.status_code == 201, response.json()
    assert response.json()["id_usuario"] is not None

    token_prof = login("prof@test.com")
    assert token_prof

    me = client.get("/profesionales/me", headers=auth(token_prof))
    assert me.status_code == 200, me.json()
    assert me.json()["id_profesional"] == id_prof

    db = TestingSessionLocal()
    usuario = (
        db.query(Usuario).filter(Usuario.rol == "profesional").one()
    )
    assert verify_password("secret123", usuario.contrasena_hash)
    db.close()


def test_cliente_no_puede_crear_cuentas_de_profesional():
    reset_db()
    _, token_cliente = create_user("cliente@test.com")
    id_prof, _, _ = crear_ficha()

    response = crear_cuenta(token_cliente, id_prof, "prof2@test.com")
    assert response.status_code == 403

    # el admin del sistema tampoco contrata personal de clinicas
    _, token_admin = create_user("cliente-admin@test.com", rol="administrador")
    assert (
        crear_cuenta(token_admin, id_prof, "prof2b@test.com").status_code
        == 403
    )


def test_cuenta_duplicada_o_ya_vinculada_es_rechazada():
    reset_db()
    id_prof, _, _ = crear_ficha()

    primera = crear_cuenta(None, id_prof, "prof3@test.com")
    assert primera.status_code == 201

    reusada = crear_cuenta(None, id_prof, "prof4@test.com")
    assert reusada.status_code == 400

    correo_duplicado = crear_cuenta(None, id_prof, "prof3@test.com")
    assert correo_duplicado.status_code == 400

    # una cuenta ya existente (cliente) no puede reutilizarse como profesional
    existente = crear_cuenta(None, id_prof, "cliente@test.com")
    assert existente.status_code == 400


def test_contrasena_de_cuenta_validada():
    reset_db()
    id_prof, _, _ = crear_ficha()

    corta = client.post(
        f"/profesionales/{id_prof}/cuenta",
        json={"correo_electronico": "prof5@test.com", "contrasena": "corta"},
        headers=auth(token_gestor_de_profesional(id_prof)),
    )
    assert corta.status_code == 422


def test_profesional_lista_solo_sus_citas():
    reset_db()
    id_prof, _, id_cita = crear_ficha()
    crear_cuenta(None, id_prof, "prof6@test.com")
    token_prof = login("prof6@test.com")

    # una cita de otro profesional no debe aparecer
    id_vet_ajena, id_otro_prof = crear_ficha_ajena()
    crear_cita_ajena(id_otro_prof, id_vet_ajena)

    mias = client.get("/citas-veterinarias/mias", headers=auth(token_prof))
    assert mias.status_code == 200
    assert [c["id_cita"] for c in mias.json()] == [id_cita]

    detalle = client.get("/citas-veterinarias/mias/9999", headers=auth(token_prof))
    assert detalle.status_code == 404


def crear_ficha_ajena() -> tuple[int, int]:
    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Ajena",
            direccion="Calle 9 #9-9",
            telefono="555987654",
        ),
    )
    profesional = create_profesional(
        db,
        ProfesionalCreate(
            id_veterinaria=veterinaria.id_veterinaria,
            nombre_completo="Dra. Otra Medico",
            especialidad="cirugia",
            numero_registro_profesional="REG-401",
        ),
    )
    ids = (veterinaria.id_veterinaria, profesional.id_profesional)
    db.close()
    return ids


def crear_cita_ajena(id_profesional: int, id_veterinaria: int) -> int:
    db = TestingSessionLocal()
    cliente = (
        db.query(Usuario).filter(Usuario.id_usuario == 1).one()
    )
    mascota = create_mascota(
        db,
        cliente.id_usuario,
        MascotaCreate(
            nombre="Rocky",
            especie="perro",
            raza="beagle",
            sexo="macho",
            fecha_nacimiento=date(2021, 5, 5),
            peso_kg="12.30",
            color_mascota="tricolor",
        ),
    )
    cita = create_cita(
        db,
        CitaVeterinariaCreate(
            id_mascota=mascota.id_mascota,
            id_profesional=id_profesional,
            id_veterinaria=id_veterinaria,
            fecha_cita=datetime.now() + timedelta(days=5),
            motivo="cirugia",
        ),
    )
    id_cita = cita.id_cita
    db.close()
    return id_cita


def test_profesional_confirma_y_completa_sus_citas():
    reset_db()
    id_prof, _, id_cita = crear_ficha()
    crear_cuenta(None, id_prof, "prof7@test.com")
    token_prof = login("prof7@test.com")

    confirmada = client.patch(
        f"/citas-veterinarias/{id_cita}/estado",
        json={"estado": "confirmada"},
        headers=auth(token_prof),
    )
    assert confirmada.status_code == 200
    assert confirmada.json()["estado"] == "confirmada"

    completada = client.patch(
        f"/citas-veterinarias/{id_cita}/estado",
        json={"estado": "completada"},
        headers=auth(token_prof),
    )
    assert completada.status_code == 200
    assert completada.json()["estado"] == "completada"


def test_estado_de_cita_solo_profesional_asignado_o_gestor():
    reset_db()
    _, token_admin = create_user("admin6@test.com", rol="administrador")
    id_prof, _, id_cita = crear_ficha()
    crear_cuenta(None, id_prof, "prof8@test.com")
    token_prof = login("prof8@test.com")

    # cliente: 403
    _, token_cliente = create_user("cliente6@test.com")
    assert (
        client.patch(
            f"/citas-veterinarias/{id_cita}/estado",
            json={"estado": "confirmada"},
            headers=auth(token_cliente),
        ).status_code
        == 403
    )

    # el dueno de la mascota tampoco, aunque la cita sea de su mascota
    _, token_dueno = create_user("dueno-masc@test.com")
    assert (
        client.patch(
            f"/citas-veterinarias/{id_cita}/estado",
            json={"estado": "confirmada"},
            headers=auth(token_dueno),
        ).status_code
        == 403
    )

    # otro profesional asignado a otra cita: 403
    id_vet_ajena, id_otro_prof = crear_ficha_ajena()
    crear_cita_ajena(id_otro_prof, id_vet_ajena)
    otra = crear_cuenta(None, id_otro_prof, "prof8b@test.com")
    assert otra.status_code == 201, otra.json()
    token_otro_prof = login("prof8b@test.com")
    assert (
        client.patch(
            f"/citas-veterinarias/{id_cita}/estado",
            json={"estado": "confirmada"},
            headers=auth(token_otro_prof),
        ).status_code
        == 403
    )

    # admin: 403 (el administrador del sistema no toca agendas)
    assert (
        client.patch(
            f"/citas-veterinarias/{id_cita}/estado",
            json={"estado": "confirmada"},
            headers=auth(token_admin),
        ).status_code
        == 403
    )


def test_contacto_de_cita_para_participantes():
    reset_db()
    id_prof, _, id_cita = crear_ficha()
    cuenta = crear_cuenta(None, id_prof, "prof9@test.com")
    id_prof_usuario = cuenta.json()["id_usuario"]
    token_prof = login("prof9@test.com")
    _, token_tercero = create_user("tercero@test.com")
    _, token_dueno_token = create_user("dueno-contacto@test.com")

    db = TestingSessionLocal()
    id_cliente = (
        db.query(Usuario)
        .filter(Usuario.correo_electronico == "cliente-ficha@test.com")
        .one()
        .id_usuario
    )
    db.close()

    for token in (login("cliente-ficha@test.com"), token_prof):
        contacto = client.get(
            f"/citas-veterinarias/{id_cita}/contacto", headers=auth(token)
        )
        assert contacto.status_code == 200, contacto.json()
        data = contacto.json()
        assert data["id_cita"] == id_cita
        assert data["id_usuario_profesional"] == id_prof_usuario
        assert data["id_usuario_cliente"] == id_cliente

    assert (
        client.get(
            f"/citas-veterinarias/{id_cita}/contacto", headers=auth(token_tercero)
        ).status_code
        == 404
    )


def test_desactivar_profesional_desactiva_su_cuenta():
    reset_db()
    _, token_admin = create_user("admin8@test.com", rol="administrador")
    id_prof, _, _ = crear_ficha()
    crear_cuenta(None, id_prof, "prof10@test.com")
    token_gestor = token_gestor_de_profesional(id_prof)

    # el admin del sistema ya no desactiva personal ajeno: 403
    assert (
        client.delete(f"/profesionales/{id_prof}", headers=auth(token_admin)).status_code
        == 403
    )

    desactivado = client.delete(
        f"/profesionales/{id_prof}", headers=auth(token_gestor)
    )
    assert desactivado.status_code == 200

    # la cuenta queda inactiva: el login es rechazado y un token viejo no sirve
    viejo = client.post(
        "/auth/login",
        data={"username": "prof10@test.com", "password": "secret123"},
    )
    assert viejo.status_code == 403

