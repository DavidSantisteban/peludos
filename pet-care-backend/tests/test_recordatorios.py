from datetime import datetime, timedelta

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
from app.models.recordatorio import Recordatorio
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


def create_user_and_token(
    email: str = "dueno-recordatorio@test.com",
) -> tuple[Usuario, str]:
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo="Dueño Recordatorio",
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return usuario, token


def create_pet_context(email: str = "dueno-recordatorio@test.com") -> tuple[int, str]:
    usuario, token = create_user_and_token(email)
    db = TestingSessionLocal()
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
    db.add(mascota)
    db.commit()
    db.refresh(mascota)
    id_mascota = mascota.id_mascota
    db.close()
    return id_mascota, token


def reminder_payload(id_mascota: int, **kwargs) -> dict:
    data = {
        "id_mascota": id_mascota,
        "titulo": "Aplicar antipulgas",
        "descripcion": "Usar pipeta mensual",
        "tipo": "Medicamento",
        "fecha_programada": (datetime.now() + timedelta(days=3)).isoformat(),
        "frecuencia": "mensual",
    }
    data.update(kwargs)
    return data


def test_create_and_list_recordatorios_for_current_user():
    reset_db()
    id_mascota, token = create_pet_context()

    response = client.post(
        "/recordatorios",
        json=reminder_payload(id_mascota),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["titulo"] == "Aplicar antipulgas"
    assert payload["tipo"] == "medicamento"
    assert payload["notificado"] is False
    assert payload["activo"] is True
    assert payload["id_mascota"] == id_mascota

    listing = client.get(
        "/recordatorios",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_update_and_deactivate_recordatorio():
    reset_db()
    id_mascota, token = create_pet_context()
    response = client.post(
        "/recordatorios",
        json=reminder_payload(id_mascota),
        headers={"Authorization": f"Bearer {token}"},
    )
    id_recordatorio = response.json()["id_recordatorio"]
    fecha_notificacion = datetime.now().isoformat()

    response = client.patch(
        f"/recordatorios/{id_recordatorio}",
        json={
            "titulo": "Aplicar pipeta",
            "notificado": True,
            "fecha_notificacion": fecha_notificacion,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["titulo"] == "Aplicar pipeta"
    assert response.json()["notificado"] is True
    assert response.json()["fecha_notificacion"] is not None

    response = client.delete(
        f"/recordatorios/{id_recordatorio}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["activo"] is False

    listing = client.get(
        "/recordatorios",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert listing.status_code == 200
    assert listing.json() == []


def test_no_puede_acceder_a_recordatorio_de_otro_usuario():
    reset_db()
    id_mascota, token_owner = create_pet_context()
    response = client.post(
        "/recordatorios",
        json=reminder_payload(id_mascota),
        headers={"Authorization": f"Bearer {token_owner}"},
    )
    id_recordatorio = response.json()["id_recordatorio"]
    _, token_other = create_user_and_token("otro-recordatorio@test.com")

    response = client.get(
        f"/recordatorios/{id_recordatorio}",
        headers={"Authorization": f"Bearer {token_other}"},
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Recordatorio no encontrado"


def test_rechaza_mascota_inexistente_o_de_otro_usuario():
    reset_db()
    id_mascota, _ = create_pet_context()
    _, token_other = create_user_and_token("otro-recordatorio@test.com")

    for invalid_pet_id in (9999, id_mascota):
        response = client.post(
            "/recordatorios",
            json=reminder_payload(invalid_pet_id),
            headers={"Authorization": f"Bearer {token_other}"},
        )
        assert response.status_code == 400
        assert "mascota" in response.json()["detail"].lower()


def test_rechaza_textos_invalidos():
    reset_db()
    id_mascota, token = create_pet_context()

    for invalid_payload in (
        reminder_payload(id_mascota, titulo="   "),
        reminder_payload(id_mascota, tipo="   "),
        reminder_payload(id_mascota, frecuencia="x" * 21),
        reminder_payload(id_mascota, descripcion="   "),
    ):
        response = client.post(
            "/recordatorios",
            json=invalid_payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422


def test_rechaza_fecha_programada_en_el_pasado():
    reset_db()
    id_mascota, token = create_pet_context()

    response = client.post(
        "/recordatorios",
        json=reminder_payload(
            id_mascota,
            fecha_programada=(datetime.now() - timedelta(days=1)).isoformat(),
        ),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422


def test_rechaza_actualizar_fecha_programada_al_pasado():
    reset_db()
    id_mascota, token = create_pet_context()
    response = client.post(
        "/recordatorios",
        json=reminder_payload(id_mascota),
        headers={"Authorization": f"Bearer {token}"},
    )
    id_recordatorio = response.json()["id_recordatorio"]

    response = client.patch(
        f"/recordatorios/{id_recordatorio}",
        json={
            "fecha_programada": (
                datetime.now() - timedelta(minutes=1)
            ).isoformat()
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422


def test_rechaza_fecha_notificacion_en_el_futuro():
    reset_db()
    id_mascota, token = create_pet_context()

    response = client.post(
        "/recordatorios",
        json=reminder_payload(
            id_mascota,
            fecha_notificacion=(datetime.now() + timedelta(days=1)).isoformat(),
        ),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422


def test_lista_recordatorio_existente_con_fecha_programada_pasada():
    reset_db()
    id_mascota, token = create_pet_context()
    db = TestingSessionLocal()
    recordatorio = Recordatorio(
        id_mascota=id_mascota,
        titulo="Control vencido",
        tipo="control",
        fecha_programada=datetime.now() - timedelta(days=1),
    )
    db.add(recordatorio)
    db.commit()
    db.close()

    response = client.get(
        "/recordatorios",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()[0]["titulo"] == "Control vencido"


def test_frecuencia_es_lista_cerrada_no_texto_libre():
    """La frecuencia solo acepta la lista compartida con el select del front."""
    reset_db()
    id_mascota, token = create_pet_context()

    for invalida in ("cada semana", "semanal2", "bimestral"):
        response = client.post(
            "/recordatorios",
            json=reminder_payload(id_mascota, frecuencia=invalida),
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422

    respuesta = client.post(
        "/recordatorios",
        json=reminder_payload(id_mascota, frecuencia="bimestral"),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert "Frecuencia inválida" in str(respuesta.json()["detail"])


def test_frecuencia_normaliza_mayusculas_y_espacios():
    reset_db()
    id_mascota, token = create_pet_context()

    response = client.post(
        "/recordatorios",
        json=reminder_payload(id_mascota, frecuencia="  MENSUAL "),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    assert response.json()["frecuencia"] == "mensual"


def test_actualizar_frecuencia_invalida_tambien_se_rechaza():
    reset_db()
    id_mascota, token = create_pet_context()
    id_recordatorio = client.post(
        "/recordatorios",
        json=reminder_payload(id_mascota),
        headers={"Authorization": f"Bearer {token}"},
    ).json()["id_recordatorio"]

    response = client.patch(
        f"/recordatorios/{id_recordatorio}",
        json={"frecuencia": "cuando se acuerde"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
