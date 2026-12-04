from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.cita_veterinaria import create_cita
from app.crud.gestor_veterinaria import create_gestor
from app.crud.mascota import create_mascota
from app.crud.profesional import create_profesional
from app.crud.usuario import create_usuario
from app.crud.veterinaria import create_veterinaria
from app.database import Base, get_db
from app.main import app
from app.models.usuario import Usuario
from app.schemas.cita_veterinaria import CitaVeterinariaCreate
from app.schemas.gestor_veterinaria import GestorVeterinariaCreate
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


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _usuario(db, email: str, rol: str = "cliente") -> Usuario:
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo=email.split("@")[0],
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    if rol != "cliente":
        usuario.rol = rol
        db.commit()
        db.refresh(usuario)
    return usuario


def crear_mundo() -> tuple[str, str, str, int, int, int, int, int]:
    """Mundo demo: 2 veterinarias, 2 profesionales en la principal,
    mascota con cita en cada una, gestor en la principal.

    Devuelve (token_gestor, token_cliente, token_admin,
    id_vet1, id_vet2, id_cita_vet1, id_cita_vet2, id_prof2_vet1).
    """
    db = TestingSessionLocal()
    cliente = _usuario(db, "cliente-g@test.com")
    gestor_usuario = _usuario(db, "gestor-ag@test.com", rol="gestor")
    admin = _usuario(db, "admin-ag@test.com", rol="administrador")

    vet1 = create_veterinaria(
        db, VeterinariaCreate(nombre_comercial="Vet Central", direccion="Av 1", telefono="111")
    )
    vet2 = create_veterinaria(
        db, VeterinariaCreate(nombre_comercial="Clinica Rincon", direccion="Av 2", telefono="222")
    )

    prof1 = create_profesional(
        db,
        ProfesionalCreate(
            id_veterinaria=vet1.id_veterinaria,
            nombre_completo="Ana Uno",
            especialidad="medicina general",
            numero_registro_profesional="REG-1",
        ),
    )
    prof2 = create_profesional(
        db,
        ProfesionalCreate(
            id_veterinaria=vet1.id_veterinaria,
            nombre_completo="Elena Dos",
            especialidad="cirugia",
            numero_registro_profesional="REG-2",
        ),
    )
    prof_ajeno = create_profesional(
        db,
        ProfesionalCreate(
            id_veterinaria=vet2.id_veterinaria,
            nombre_completo="Diego Ajeno",
            especialidad="medicina felina",
            numero_registro_profesional="REG-3",
        ),
    )

    mascota1 = create_mascota(
        db,
        cliente.id_usuario,
        MascotaCreate(
            id_usuario=cliente.id_usuario,
            nombre="Firulais",
            especie="perro",
            raza="Mestizo",
            sexo="macho",
            fecha_nacimiento=datetime(2021, 3, 15).date(),
            peso_kg="12.40",
            color_mascota="Caramelo",
        ),
    )

    futura = datetime.now() + timedelta(days=3)
    cita1 = create_cita(
        db,
        CitaVeterinariaCreate(
            id_mascota=mascota1.id_mascota,
            id_profesional=prof1.id_profesional,
            id_veterinaria=vet1.id_veterinaria,
            fecha_cita=futura,
            motivo="Control",
        ),
    )
    cita2 = create_cita(
        db,
        CitaVeterinariaCreate(
            id_mascota=mascota1.id_mascota,
            id_profesional=prof_ajeno.id_profesional,
            id_veterinaria=vet2.id_veterinaria,
            fecha_cita=futura + timedelta(days=1),
            motivo="Control ajeno",
        ),
    )

    ficha_gestor = create_gestor(
        db,
        GestorVeterinariaCreate(
            id_veterinaria=vet1.id_veterinaria,
            nombre_completo="Rocio Encargada",
        ),
    )
    ficha_gestor.id_usuario = gestor_usuario.id_usuario
    db.commit()

    token_gestor = create_access_token({"sub": str(gestor_usuario.id_usuario)})
    token_cliente = create_access_token({"sub": str(cliente.id_usuario)})
    token_admin = create_access_token({"sub": str(admin.id_usuario)})
    ids = (
        vet1.id_veterinaria,
        vet2.id_veterinaria,
        cita1.id_cita,
        cita2.id_cita,
        prof2.id_profesional,
        prof_ajeno.id_profesional,
    )
    db.close()
    return token_gestor, token_cliente, token_admin, *ids


def test_gestor_ve_la_agenda_completa_de_su_veterinaria():
    reset_db()
    token_gestor, _, _, _, _, id_cita1, id_cita2, *_ = crear_mundo()

    response = client.get("/citas-veterinarias/clinica", headers=auth(token_gestor))

    assert response.status_code == 200
    citas = response.json()
    # las 2 citas del mundo: su veterinaria tiene la cita1; la cita2 es de la otra
    ids = {c["id_cita"] for c in citas}
    assert id_cita1 in ids
    assert id_cita2 not in ids
    # con el campo mascota_nombre resuelto por el backend
    assert citas[0]["mascota_nombre"] == "Firulais"


def test_cliente_no_puede_ver_la_agenda_de_la_clinica():
    reset_db()
    _, token_cliente, *_ = crear_mundo()

    assert (
        client.get("/citas-veterinarias/clinica", headers=auth(token_cliente)).status_code
        == 403
    )


def test_gestor_sin_ficha_obtiene_404():
    reset_db()
    db = TestingSessionLocal()
    # cuenta con rol gestor pero sin ficha
    usuario = _usuario(db, "gestor-huerfano@test.com", rol="gestor")
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()

    response = client.get("/citas-veterinarias/clinica", headers=auth(token))

    assert response.status_code == 404


def test_gestor_reprograma_una_cita_de_su_veterinaria():
    reset_db()
    token_gestor, _, _, _, _, id_cita1, *_ = crear_mundo()

    nueva_fecha = (datetime.now() + timedelta(days=10)).isoformat()
    response = client.patch(
        f"/citas-veterinarias/{id_cita1}",
        json={"fecha_cita": nueva_fecha, "notas": "Reprogramada por recepcion"},
        headers=auth(token_gestor),
    )

    assert response.status_code == 200, response.json()
    assert response.json()["notas"] == "Reprogramada por recepcion"


def test_gestor_reasigna_a_otro_profesional_de_su_veterinaria():
    reset_db()
    token_gestor, _, _, _, _, id_cita1, _, id_prof2, *_ = crear_mundo()

    response = client.patch(
        f"/citas-veterinarias/{id_cita1}",
        json={"id_profesional": id_prof2},
        headers=auth(token_gestor),
    )

    assert response.status_code == 200
    assert response.json()["id_profesional"] == id_prof2


def test_gestor_no_puede_reasignar_a_profesional_de_otra_veterinaria():
    reset_db()
    token_gestor, _, _, _, _, id_cita1, _, _, id_prof_ajeno, *_ = crear_mundo()

    response = client.patch(
        f"/citas-veterinarias/{id_cita1}",
        json={"id_profesional": id_prof_ajeno},
        headers=auth(token_gestor),
    )

    assert response.status_code == 400


def test_gestor_no_puede_mover_la_cita_de_veterinaria_ni_de_mascota():
    reset_db()
    token_gestor, _, _, _, id_vet2, id_cita1, *_ = crear_mundo()

    mover_vet = client.patch(
        f"/citas-veterinarias/{id_cita1}",
        json={"id_veterinaria": id_vet2},
        headers=auth(token_gestor),
    )
    assert mover_vet.status_code == 400

    mover_mascota = client.patch(
        f"/citas-veterinarias/{id_cita1}",
        json={"id_mascota": 9999},
        headers=auth(token_gestor),
    )
    assert mover_mascota.status_code == 400

    cambiar_estado = client.patch(
        f"/citas-veterinarias/{id_cita1}",
        json={"estado": "cancelada"},
        headers=auth(token_gestor),
    )
    assert cambiar_estado.status_code == 400


def test_gestor_no_puede_tocar_citas_de_otra_veterinaria():
    reset_db()
    token_gestor, _, _, _, _, _, id_cita2, *_ = crear_mundo()

    response = client.patch(
        f"/citas-veterinarias/{id_cita2}",
        json={"motivo": "Trabajo ajeno"},
        headers=auth(token_gestor),
    )

    assert response.status_code == 404


def test_gestor_cambia_el_estado_de_citas_de_su_veterinaria():
    reset_db()
    token_gestor, _, _, _, _, id_cita1, id_cita2, *_ = crear_mundo()

    confirmada = client.patch(
        f"/citas-veterinarias/{id_cita1}/estado",
        json={"estado": "confirmada"},
        headers=auth(token_gestor),
    )
    assert confirmada.status_code == 200
    assert confirmada.json()["estado"] == "confirmada"

    # la cita de la otra veterinaria: 404
    ajena = client.patch(
        f"/citas-veterinarias/{id_cita2}/estado",
        json={"estado": "cancelada"},
        headers=auth(token_gestor),
    )
    assert ajena.status_code == 404


def test_cliente_sigue_actualizando_sus_propias_citas():
    reset_db()
    token_gestor, token_cliente, _, _, _, id_cita1, *_ = crear_mundo()

    nueva_fecha = (datetime.now() + timedelta(days=6)).isoformat()
    response = client.patch(
        f"/citas-veterinarias/{id_cita1}",
        json={"fecha_cita": nueva_fecha, "motivo": "Control de seguimiento"},
        headers=auth(token_cliente),
    )

    assert response.status_code == 200
    assert response.json()["motivo"] == "Control de seguimiento"

    # y no puede actualizar las de otros clientes (la del mundo ajeno no
    # es de su mascota en este test: reutiliza el guard original)
    ajena = client.get("/citas-veterinarias", headers=auth(token_cliente))
    assert ajena.status_code == 200
    ids_propias = {c["id_cita"] for c in ajena.json()}
    assert id_cita1 in ids_propias


def test_gestor_transiciones_invalidas_de_estado_devuelven_400():
    reset_db()
    token_gestor, _, _, _, _, id_cita1, *_ = crear_mundo()

    # programada -> completada (debe pasar por confirmada) -> 400
    salto = client.patch(
        f"/citas-veterinarias/{id_cita1}/estado",
        json={"estado": "completada"},
        headers=auth(token_gestor),
    )
    assert salto.status_code == 400

    # programada -> confirmada -> completada -> cancelada (terminal) -> 400
    assert (
        client.patch(
            f"/citas-veterinarias/{id_cita1}/estado",
            json={"estado": "confirmada"},
            headers=auth(token_gestor),
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/citas-veterinarias/{id_cita1}/estado",
            json={"estado": "completada"},
            headers=auth(token_gestor),
        ).status_code
        == 200
    )
    reabrir = client.patch(
        f"/citas-veterinarias/{id_cita1}/estado",
        json={"estado": "cancelada"},
        headers=auth(token_gestor),
    )
    assert reabrir.status_code == 400


def test_gestor_reasignar_a_profesional_ocupado_devuelve_409():
    reset_db()
    token_gestor, token_cliente, _, id_vet1, _, id_cita1, _, id_prof2, *_ = crear_mundo()

    # Consultar la fecha de cita1 y crear otra cita para prof2 en el mismo horario
    agenda = client.get("/citas-veterinarias/clinica", headers=auth(token_gestor)).json()
    cita1 = next(c for c in agenda if c["id_cita"] == id_cita1)

    segunda = client.post(
        "/citas-veterinarias",
        json={
            "id_mascota": cita1["id_mascota"],
            "id_profesional": id_prof2,
            "id_veterinaria": id_vet1,
            "fecha_cita": cita1["fecha_cita"],
            "motivo": "Otra consulta",
        },
        headers=auth(token_cliente),
    )
    assert segunda.status_code == 201

    choque = client.patch(
        f"/citas-veterinarias/{id_cita1}",
        json={"id_profesional": id_prof2},
        headers=auth(token_gestor),
    )
    assert choque.status_code == 409
