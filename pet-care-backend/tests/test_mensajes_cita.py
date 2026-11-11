from datetime import datetime, timedelta, date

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


def crear_cita_de_dueno(
    id_usuario: int, id_profesional: int
) -> tuple[int, int]:
    """Cita de una mascota del usuario. Devuelve (id_vet, id_cita)."""
    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Mensaje",
            direccion="Av. Principal 123",
            telefono="555123456",
        ),
    )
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
    cita = create_cita(
        db,
        CitaVeterinariaCreate(
            id_mascota=mascota.id_mascota,
            id_profesional=id_profesional,
            id_veterinaria=veterinaria.id_veterinaria,
            fecha_cita=datetime.now() + timedelta(days=3),
            motivo="control general",
        ),
    )
    ids = (veterinaria.id_veterinaria, cita.id_cita)
    db.close()
    return ids


def crear_ficha_profesional(numero: str = "REG-300") -> int:
    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Ficha",
            direccion="Calle 1 #2-3",
            telefono="555123456",
        ),
    )
    profesional = create_profesional(
        db,
        ProfesionalCreate(
            id_veterinaria=veterinaria.id_veterinaria,
            nombre_completo="Dra. Elena Ruiz",
            especialidad="medicina general",
            numero_registro_profesional=numero,
        ),
    )
    ids = (veterinaria.id_veterinaria, profesional.id_profesional)
    db.close()
    return ids


def login(correo: str) -> str:
    login = client.post(
        "/auth/login",
        data={"username": correo, "password": "secret123"},
    )
    assert login.status_code == 200, login.json()
    return login.json()["access_token"]


def test_cliente_y_profesional_conversan_por_cita():
    """El hilo de cita une cliente y profesional; ambos pueden escribir."""
    reset_db()
    dueno, _ = create_user("dueno@test.com")
    id_vet, id_prof = crear_ficha_profesional()
    id_vet_cita, id_cita = crear_cita_de_dueno(dueno.id_usuario, id_prof)

    cuenta = client.post(
        f"/profesionales/{id_prof}/cuenta",
        json={
            "correo_electronico": "prof@test.com",
            "contrasena": "secret123",
        },
        headers=auth(token_gestor_de_profesional(id_prof)),
    )
    assert cuenta.status_code == 201, cuenta.json()
    id_prof_usuario = cuenta.json()["id_usuario"]

    token_prof = login("prof@test.com")

    mensaje_cliente = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": id_prof_usuario,
            "id_veterinaria": id_vet_cita,
            "id_cita": id_cita,
            "contenido": "¿La consulta sigue a la misma hora?",
        },
        headers=auth(login("dueno@test.com")),
    )
    assert mensaje_cliente.status_code == 201, mensaje_cliente.json()

    respuesta = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": dueno.id_usuario,
            "id_veterinaria": id_vet_cita,
            "id_cita": id_cita,
            "contenido": "Eso si, la vista es a las 10am",
        },
        headers=auth(token_prof),
    )
    assert respuesta.status_code == 201, respuesta.json()

    hilo = client.get(f"/mensajes/cita/{id_cita}", headers=auth(token_prof))
    assert hilo.status_code == 200
    assert len(hilo.json()) == 2


def test_usuario_ajeno_no_puede_inyectar_mensajes_en_cita_ajena():
    reset_db()
    dueno, _ = create_user("dueno2@test.com")
    _, token_atacante = create_user("atacante@test.com")
    id_vet, id_prof = crear_ficha_profesional("REG-301")
    _, id_cita = crear_cita_de_dueno(dueno.id_usuario, id_prof)
    cuenta = client.post(
        f"/profesionales/{id_prof}/cuenta",
        json={
            "correo_electronico": "prof2@test.com",
            "contrasena": "secret123",
        },
        headers=auth(token_gestor_de_profesional(id_prof)),
    )
    id_prof_usuario = cuenta.json()["id_usuario"]

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": id_prof_usuario,
            "id_veterinaria": id_vet,
            "id_cita": id_cita,
            "contenido": "mensaje inyectado",
        },
        headers=auth(token_atacante),
    )
    assert response.status_code == 403


def test_destinatario_fuera_del_hilo_de_cita_es_rechazado():
    reset_db()
    dueno, token_dueno = create_user("dueno3@test.com")
    tercero, _ = create_user("tercero@test.com")
    id_vet, id_prof = crear_ficha_profesional("REG-302")
    id_vet_cita, id_cita = crear_cita_de_dueno(dueno.id_usuario, id_prof)
    cuenta = client.post(
        f"/profesionales/{id_prof}/cuenta",
        json={
            "correo_electronico": "prof3@test.com",
            "contrasena": "secret123",
        },
        headers=auth(token_gestor_de_profesional(id_prof)),
    )
    id_prof_usuario = cuenta.json()["id_usuario"]

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": tercero.id_usuario,
            "id_veterinaria": id_vet_cita,
            "id_cita": id_cita,
            "contenido": "usuario que no es contraparte",
        },
        headers=auth(token_dueno),
    )
    assert response.status_code == 400


def test_veterinaria_inconsistente_con_la_cita_es_rechazada():
    reset_db()
    dueno, token_dueno = create_user("dueno4@test.com")
    id_vet, id_prof = crear_ficha_profesional("REG-303")
    id_vet_cita, id_cita = crear_cita_de_dueno(dueno.id_usuario, id_prof)
    cuenta = client.post(
        f"/profesionales/{id_prof}/cuenta",
        json={
            "correo_electronico": "prof4@test.com",
            "contrasena": "secret123",
        },
        headers=auth(token_gestor_de_profesional(id_prof)),
    )
    id_prof_usuario = cuenta.json()["id_usuario"]
    otra = TestingSessionLocal()
    from app.crud.veterinaria import create_veterinaria as crear_vet

    otra_vet = crear_vet(
        otra,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Otra",
            direccion="Calle 9 #9-9",
            telefono="555987654",
        ),
    )
    id_otra = otra_vet.id_veterinaria
    otra.close()

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": id_prof_usuario,
            "id_veterinaria": id_otra,
            "id_cita": id_cita,
            "contenido": "mensaje con referencia cruzada",
        },
        headers=auth(token_dueno),
    )
    assert response.status_code == 400


def test_profesional_sin_cuenta_no_tiene_contraparte():
    """Sin cuenta no se puede abrir chat: la contraparte es None."""
    reset_db()
    dueno, token_dueno = create_user("dueno5@test.com")
    _, id_prof = crear_ficha_profesional("REG-304")
    id_vet_cita, id_cita = crear_cita_de_dueno(dueno.id_usuario, id_prof)

    contacto = client.get(
        f"/citas-veterinarias/{id_cita}/contacto", headers=auth(token_dueno)
    )
    assert contacto.status_code == 200
    assert contacto.json()["id_usuario_profesional"] is None

    response = client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": dueno.id_usuario,
            "id_veterinaria": id_vet_cita,
            "id_cita": id_cita,
            "contenido": "no hay quien reciba esto",
        },
        headers=auth(token_dueno),
    )
    assert response.status_code in (400, 403)


def test_hilo_de_cita_solo_participantes():
    reset_db()
    dueno, token_dueno = create_user("dueno6@test.com")
    _, token_atacante = create_user("atacante6@test.com")
    id_vet, id_prof = crear_ficha_profesional("REG-305")
    id_vet_cita, id_cita = crear_cita_de_dueno(dueno.id_usuario, id_prof)
    cuenta = client.post(
        f"/profesionales/{id_prof}/cuenta",
        json={
            "correo_electronico": "prof6@test.com",
            "contrasena": "secret123",
        },
        headers=auth(token_gestor_de_profesional(id_prof)),
    )
    assert cuenta.status_code == 201
    id_prof_usuario = cuenta.json()["id_usuario"]
    token_prof = login("prof6@test.com")

    client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": id_prof_usuario,
            "id_veterinaria": id_vet_cita,
            "id_cita": id_cita,
            "contenido": "hola",
        },
        headers=auth(token_dueno),
    )
    assert (
        client.get(f"/mensajes/cita/{id_cita}", headers=auth(token_prof)).status_code
        == 200
    )
    assert (
        client.get(f"/mensajes/cita/{id_cita}", headers=auth(token_atacante)).status_code
        == 404
    )


def test_contador_de_no_leidos():
    reset_db()
    dueno, token_dueno = create_user("dueno7@test.com")
    id_vet, id_prof = crear_ficha_profesional("REG-306")
    id_vet_cita, id_cita = crear_cita_de_dueno(dueno.id_usuario, id_prof)
    cuenta = client.post(
        f"/profesionales/{id_prof}/cuenta",
        json={
            "correo_electronico": "prof7@test.com",
            "contrasena": "secret123",
        },
        headers=auth(token_gestor_de_profesional(id_prof)),
    )
    assert cuenta.status_code == 201, cuenta.json()
    id_prof_usuario = cuenta.json()["id_usuario"]
    token_prof = login("prof7@test.com")

    assert client.post(
        "/mensajes",
        json={
            "id_usuario_destinatario": id_prof_usuario,
            "id_veterinaria": id_vet_cita,
            "id_cita": id_cita,
            "contenido": "primero",
        },
        headers=auth(token_dueno),
    ).status_code == 201

    antes = client.get("/mensajes/no-leidos", headers=auth(token_prof))
    assert antes.json()["no_leidos"] == 1

    id_mensaje = client.get(
        f"/mensajes/cita/{id_cita}", headers=auth(token_prof)
    ).json()[0]["id_mensaje"]
    leido = client.patch(
        f"/mensajes/{id_mensaje}/leido", headers=auth(token_prof)
    )
    assert leido.status_code == 200

    despues = client.get("/mensajes/no-leidos", headers=auth(token_prof))
    assert despues.json()["no_leidos"] == 0
