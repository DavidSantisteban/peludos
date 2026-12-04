from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.usuario import create_usuario
from app.database import Base, get_db
from app.main import app
from app.models.mascota import Mascota
from app.models.profesional import Profesional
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


def create_user_and_token(email: str = "dueno@test.com") -> tuple[Usuario, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Dueño Test",
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return usuario, token


def create_appointment_context() -> tuple[int, str, int, int]:
    usuario, token = create_user_and_token()
    db = TestingSessionLocal()
    veterinaria = Veterinaria(
        nombre_comercial="Buenas Mascotas Clinic",
        direccion="Av. Principal 123",
        telefono="+56 9 1234 5678",
    )
    db.add(veterinaria)
    db.flush()
    profesional = Profesional(
        id_veterinaria=veterinaria.id_veterinaria,
        nombre_completo="Juan Perez",
        especialidad="Cirugia General",
        numero_registro_profesional="REG-12345",
    )
    mascota = Mascota(
        id_usuario=usuario.id_usuario,
        nombre="Luna",
        especie="Perro",
        raza="Labrador",
        sexo="hembra",
        fecha_nacimiento=datetime(2020, 1, 15).date(),
        peso_kg="18.50",
        color_mascota="Dorado",
    )
    db.add_all([profesional, mascota])
    db.commit()
    db.refresh(profesional)
    db.refresh(mascota)
    ids = (mascota.id_mascota, token, profesional.id_profesional)
    veterinaria_id = veterinaria.id_veterinaria
    db.close()
    return ids[0], ids[1], ids[2], veterinaria_id


def appointment_payload(
    id_mascota: int, id_profesional: int, id_veterinaria: int, **kwargs
) -> dict:
    data = {
        "id_mascota": id_mascota,
        "id_profesional": id_profesional,
        "id_veterinaria": id_veterinaria,
        "fecha_cita": (datetime.now() + timedelta(days=2)).isoformat(),
        "motivo": "Control anual",
        "notas": "Llevar carnet de vacunas",
    }
    data.update(kwargs)
    return data


def test_create_and_list_citas_for_current_user():
    reset_db()
    id_mascota, token, id_profesional, id_veterinaria = create_appointment_context()

    response = client.post(
        "/citas-veterinarias",
        json=appointment_payload(id_mascota, id_profesional, id_veterinaria),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["motivo"] == "Control anual"
    assert payload["estado"] == "programada"
    assert payload["id_mascota"] == id_mascota

    listing = client.get(
        "/citas-veterinarias",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert listing.status_code == 200
    assert len(listing.json()) == 1
    # el backend resuelve el nombre de la mascota (column_property):
    # el profesional no puede leer fichas ajenas para resolverlo
    assert listing.json()[0]["mascota_nombre"] == "Luna"


def test_profesional_ve_el_nombre_de_la_mascota_de_sus_citas():
    reset_db()
    id_mascota, token_cliente, _, id_veterinaria = create_appointment_context()

    # usuario con rol profesional y ficha vinculada (get_citas_by_profesional
    # une por Profesional.id_usuario)
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Juan Perez",
            correo_electronico="pro.cita@test.com",
            contrasena="secret123",
            rol="profesional",
        ),
    )
    # el crud no asigna rol al crear (por diseño); en tests se setea directo
    usuario.rol = "profesional"
    db.flush()
    ficha_pro = Profesional(
        id_veterinaria=id_veterinaria,
        id_usuario=usuario.id_usuario,
        nombre_completo="Juan Perez",
        especialidad="Cirugia General",
        numero_registro_profesional="REG-99999",
    )
    db.add(ficha_pro)
    db.commit()
    db.refresh(ficha_pro)
    id_ficha = ficha_pro.id_profesional
    token_pro = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()

    # el cliente agenda con la ficha del profesional autenticado
    response = client.post(
        "/citas-veterinarias",
        json=appointment_payload(id_mascota, id_ficha, id_veterinaria),
        headers={"Authorization": f"Bearer {token_cliente}"},
    )
    assert response.status_code == 201

    # el listado propio del profesional resuelve el nombre de la mascota
    listing = client.get(
        "/citas-veterinarias/mias",
        headers={"Authorization": f"Bearer {token_pro}"},
    )
    assert listing.status_code == 200
    assert len(listing.json()) == 1
    assert listing.json()[0]["mascota_nombre"] == "Luna"


def test_update_and_cancel_cita():
    reset_db()
    id_mascota, token, id_profesional, id_veterinaria = create_appointment_context()
    response = client.post(
        "/citas-veterinarias",
        json=appointment_payload(id_mascota, id_profesional, id_veterinaria),
        headers={"Authorization": f"Bearer {token}"},
    )
    id_cita = response.json()["id_cita"]

    response = client.patch(
        f"/citas-veterinarias/{id_cita}",
        json={"motivo": "Control de seguimiento"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["motivo"] == "Control de seguimiento"
    assert response.json()["estado"] == "programada"

    response = client.delete(
        f"/citas-veterinarias/{id_cita}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["estado"] == "cancelada"


def test_cliente_no_puede_fijar_estado_al_crear_ni_editar():
    reset_db()
    id_mascota, token, id_profesional, id_veterinaria = create_appointment_context()

    creacion = client.post(
        "/citas-veterinarias",
        json=appointment_payload(
            id_mascota, id_profesional, id_veterinaria, estado="confirmada"
        ),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert creacion.status_code == 422

    creada = client.post(
        "/citas-veterinarias",
        json=appointment_payload(id_mascota, id_profesional, id_veterinaria),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert creada.status_code == 201
    id_cita = creada.json()["id_cita"]

    edicion = client.patch(
        f"/citas-veterinarias/{id_cita}",
        json={"estado": "confirmada"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert edicion.status_code == 400


def test_no_puede_cancelar_ni_editar_cita_cerrada():
    reset_db()
    id_mascota, token, id_profesional, id_veterinaria = create_appointment_context()
    creada = client.post(
        "/citas-veterinarias",
        json=appointment_payload(id_mascota, id_profesional, id_veterinaria),
        headers={"Authorization": f"Bearer {token}"},
    )
    id_cita = creada.json()["id_cita"]

    assert (
        client.delete(
            f"/citas-veterinarias/{id_cita}",
            headers={"Authorization": f"Bearer {token}"},
        ).status_code
        == 200
    )
    # Ya cancelada: no puede volver a cancelarse ni editarse
    assert (
        client.delete(
            f"/citas-veterinarias/{id_cita}",
            headers={"Authorization": f"Bearer {token}"},
        ).status_code
        == 400
    )
    assert (
        client.patch(
            f"/citas-veterinarias/{id_cita}",
            json={"motivo": "Intento reabrir"},
            headers={"Authorization": f"Bearer {token}"},
        ).status_code
        == 400
    )


def test_conflicto_de_horario_para_mismo_profesional_devuelve_409():
    reset_db()
    id_mascota, token, id_profesional, id_veterinaria = create_appointment_context()
    base = (datetime.now(timezone.utc) + timedelta(days=3)).replace(
        second=0, microsecond=0
    )

    primera = client.post(
        "/citas-veterinarias",
        json=appointment_payload(
            id_mascota, id_profesional, id_veterinaria, fecha_cita=base.isoformat()
        ),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert primera.status_code == 201
    id_primera = primera.json()["id_cita"]

    # Mismo horario exacto -> 409
    choque_exacto = client.post(
        "/citas-veterinarias",
        json=appointment_payload(
            id_mascota, id_profesional, id_veterinaria, fecha_cita=base.isoformat()
        ),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert choque_exacto.status_code == 409

    # Dentro de la ventana de 30 min (+15 min) -> 409
    choque_ventana = client.post(
        "/citas-veterinarias",
        json=appointment_payload(
            id_mascota,
            id_profesional,
            id_veterinaria,
            fecha_cita=(base + timedelta(minutes=15)).isoformat(),
        ),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert choque_ventana.status_code == 409

    # A +30 min exactos ya esta libre -> 201
    libre = client.post(
        "/citas-veterinarias",
        json=appointment_payload(
            id_mascota,
            id_profesional,
            id_veterinaria,
            fecha_cita=(base + timedelta(minutes=30)).isoformat(),
        ),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert libre.status_code == 201

    # Al cancelar la primera, el horario original vuelve a quedar libre -> 201
    assert (
        client.delete(
            f"/citas-veterinarias/{id_primera}",
            headers={"Authorization": f"Bearer {token}"},
        ).status_code
        == 200
    )
    reemplazo = client.post(
        "/citas-veterinarias",
        json=appointment_payload(
            id_mascota, id_profesional, id_veterinaria, fecha_cita=base.isoformat()
        ),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert reemplazo.status_code == 201


def test_fecha_cita_con_offset_utc_menos_5_futura_es_aceptada():
    reset_db()
    id_mascota, token, id_profesional, id_veterinaria = create_appointment_context()
    tz_col = timezone(timedelta(hours=-5))
    futura_local = datetime.now(tz_col) + timedelta(hours=1)

    response = client.post(
        "/citas-veterinarias",
        json=appointment_payload(
            id_mascota,
            id_profesional,
            id_veterinaria,
            fecha_cita=futura_local.isoformat(),
        ),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201


def test_no_puede_acceder_a_cita_de_otro_usuario():
    reset_db()
    id_mascota, token_owner, id_profesional, id_veterinaria = create_appointment_context()
    response = client.post(
        "/citas-veterinarias",
        json=appointment_payload(id_mascota, id_profesional, id_veterinaria),
        headers={"Authorization": f"Bearer {token_owner}"},
    )
    id_cita = response.json()["id_cita"]
    _, token_other = create_user_and_token("otro@test.com")

    response = client.get(
        f"/citas-veterinarias/{id_cita}",
        headers={"Authorization": f"Bearer {token_other}"},
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Cita veterinaria no encontrada"


def test_rechaza_referencias_inconsistentes():
    reset_db()
    id_mascota, token, id_profesional, _ = create_appointment_context()

    response = client.post(
        "/citas-veterinarias",
        json=appointment_payload(id_mascota, id_profesional, 9999),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
    assert "profesional" in response.json()["detail"].lower()


def test_rechaza_motivo_vacio_y_estado_invalido():
    reset_db()
    id_mascota, token, id_profesional, id_veterinaria = create_appointment_context()

    for invalid_payload in (
        appointment_payload(id_mascota, id_profesional, id_veterinaria, motivo="   "),
        appointment_payload(id_mascota, id_profesional, id_veterinaria, estado="pendiente"),
    ):
        response = client.post(
            "/citas-veterinarias",
            json=invalid_payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422


def test_cita_en_el_pasado_es_rechazada_al_crear():
    reset_db()
    id_mascota, token, id_profesional, id_veterinaria = create_appointment_context()

    response = client.post(
        "/citas-veterinarias",
        json=appointment_payload(
            id_mascota,
            id_profesional,
            id_veterinaria,
            fecha_cita=(datetime.now() - timedelta(days=1)).isoformat(),
        ),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422
    assert "no puede estar en el pasado" in response.text


def test_reprogramar_cita_al_pasado_es_rechazado():
    reset_db()
    id_mascota, token, id_profesional, id_veterinaria = create_appointment_context()
    cita = client.post(
        "/citas-veterinarias",
        json=appointment_payload(id_mascota, id_profesional, id_veterinaria),
        headers={"Authorization": f"Bearer {token}"},
    )
    id_cita = cita.json()["id_cita"]

    response = client.patch(
        f"/citas-veterinarias/{id_cita}",
        json={"fecha_cita": (datetime.now() - timedelta(hours=2)).isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422
