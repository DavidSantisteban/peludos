from datetime import date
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
from app.models.mascota import Mascota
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


def payload_mascota_valida(**kwargs) -> dict:
    datos = {
        "nombre": "Luna",
        "especie": "perro",
        "raza": "labrador retriever",
        "sexo": "hembra",
        "fecha_nacimiento": "2020-01-15",
        "peso_kg": "18.50",
        "color_mascota": "dorado",
        "numero_chip": "123456789012345",
    }
    datos.update(kwargs)
    return datos


def test_create_and_list_mascotas_for_current_user():
    reset_db()
    _, token = create_user_and_token()

    response = client.post(
        "/mascotas",
        json=payload_mascota_valida(),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["nombre"] == "Luna"
    assert payload["especie"] == "Perro"
    assert payload["raza"] == "Labrador Retriever"
    assert payload["sexo"] == "hembra"
    assert payload["color_mascota"] == "Dorado"
    assert payload["numero_chip"] == "123456789012345"
    assert payload["id_usuario"] > 0

    listing = client.get(
        "/mascotas/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_cannot_access_other_users_pets():
    reset_db()
    _, token_owner = create_user_and_token("owner@test.com")
    _, other_token = create_user_and_token("another@test.com")

    db = TestingSessionLocal()
    mascota = Mascota(
        id_usuario=1,
        nombre="Max",
        especie="Gato",
        raza="Siames",
        sexo="macho",
        fecha_nacimiento=date(2021, 5, 10),
        peso_kg=Decimal("4.20"),
        color_mascota="Blanco",
        activo=True,
    )
    db.add(mascota)
    db.commit()
    db.refresh(mascota)
    db.close()

    response = client.get(
        f"/mascotas/{mascota.id_mascota}",
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Mascota no encontrada"

    response = client.patch(
        f"/mascotas/{mascota.id_mascota}",
        json={"nombre": "Otro nombre"},
        headers={"Authorization": f"Bearer {token_owner}"},
    )
    assert response.status_code == 200
    assert response.json()["nombre"] == "Otro Nombre"


def test_soft_delete_pet():
    reset_db()
    _, token = create_user_and_token()

    response = client.post(
        "/mascotas",
        json=payload_mascota_valida(nombre="Milo"),
        headers={"Authorization": f"Bearer {token}"},
    )
    mascota_id = response.json()["id_mascota"]

    response = client.delete(
        f"/mascotas/{mascota_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["activo"] is False

    response = client.get(
        f"/mascotas/{mascota_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 404


def test_rechaza_campos_requeridos_faltantes():
    reset_db()
    _, token = create_user_and_token()

    campos_requeridos = [
        "nombre",
        "especie",
        "raza",
        "sexo",
        "fecha_nacimiento",
        "peso_kg",
        "color_mascota",
    ]
    for campo in campos_requeridos:
        invalido = payload_mascota_valida()
        del invalido[campo]
        response = client.post(
            "/mascotas",
            json=invalido,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422


def test_rechaza_nombre_vacio_o_solo_espacios():
    reset_db()
    _, token = create_user_and_token()

    for nombre_invalido in ("", "   "):
        response = client.post(
            "/mascotas",
            json=payload_mascota_valida(nombre=nombre_invalido),
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422


def test_rechaza_especie_vacia_o_solo_espacios():
    reset_db()
    _, token = create_user_and_token()

    for especie_invalida in ("", "   "):
        response = client.post(
            "/mascotas",
            json=payload_mascota_valida(especie=especie_invalida),
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422


def test_rechaza_raza_vacia_o_solo_espacios():
    reset_db()
    _, token = create_user_and_token()

    for raza_invalida in ("", "   "):
        response = client.post(
            "/mascotas",
            json=payload_mascota_valida(raza=raza_invalida),
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422


def test_rechaza_color_vacio_o_solo_espacios():
    reset_db()
    _, token = create_user_and_token()

    for color_invalido in ("", "   "):
        response = client.post(
            "/mascotas",
            json=payload_mascota_valida(color_mascota=color_invalido),
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422


def test_rechaza_peso_cero_o_negativo():
    reset_db()
    _, token = create_user_and_token()

    for peso_invalido in ("0", "-1.5"):
        response = client.post(
            "/mascotas",
            json=payload_mascota_valida(peso_kg=peso_invalido),
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422


def test_valida_y_normaliza_sexo():
    reset_db()
    _, token = create_user_and_token()

    for valor_sexo, esperado in (("MACHO", "macho"), ("  Hembra  ", "hembra"), ("macho", "macho")):
        response = client.post(
            "/mascotas",
            json=payload_mascota_valida(sexo=valor_sexo, numero_chip=None),
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 201
        assert response.json()["sexo"] == esperado

    for sexo_invalido in ("desconocido", "otro", "h", "m", "", "   "):
        response = client.post(
            "/mascotas",
            json=payload_mascota_valida(sexo=sexo_invalido, numero_chip=None),
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422


def test_valida_longitud_numero_chip():
    reset_db()
    _, token = create_user_and_token()

    # Exactamente 15 caracteres: válido
    chip_15 = "123456789012345"
    response = client.post(
        "/mascotas",
        json=payload_mascota_valida(numero_chip=chip_15),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    assert response.json()["numero_chip"] == chip_15

    # Menos de 15 caracteres: rechazado
    for chip_corto in ("1234", "12345678901234", "CHIP-01"):
        response = client.post(
            "/mascotas",
            json=payload_mascota_valida(numero_chip=chip_corto),
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422

    # Más de 15 caracteres: rechazado
    chip_16 = "1234567890123456"
    response = client.post(
        "/mascotas",
        json=payload_mascota_valida(numero_chip=chip_16),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422


def test_normalizacion_de_mayusculas_y_espacios():
    reset_db()
    _, token = create_user_and_token()

    response = client.post(
        "/mascotas",
        json={
            "nombre": "  luna maria  ",
            "especie": "  gato  ",
            "raza": "  angora turco  ",
            "sexo": "  HEMBRA  ",
            "fecha_nacimiento": "2022-03-01",
            "peso_kg": "  3.75  ",
            "color_mascota": "  blanco con gris  ",
            "numero_chip": "  123456789012345  ",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["nombre"] == "Luna Maria"
    assert payload["especie"] == "Gato"
    assert payload["raza"] == "Angora Turco"
    assert payload["sexo"] == "hembra"
    assert payload["color_mascota"] == "Blanco con gris"
    assert payload["numero_chip"] == "123456789012345"
    assert payload["peso_kg"] == "3.75"


def test_update_valida_y_normaliza_campos():
    reset_db()
    _, token = create_user_and_token()

    response = client.post(
        "/mascotas",
        json=payload_mascota_valida(),
        headers={"Authorization": f"Bearer {token}"},
    )
    mascota_id = response.json()["id_mascota"]

    response = client.patch(
        f"/mascotas/{mascota_id}",
        json={
            "raza": "  pastor aleman  ",
            "sexo": "MACHO",
            "color_mascota": "  negro fuego  ",
            "peso_kg": "25.00",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["raza"] == "Pastor Aleman"
    assert payload["sexo"] == "macho"
    assert payload["color_mascota"] == "Negro fuego"
    assert payload["peso_kg"] == "25.00"

    response = client.patch(
        f"/mascotas/{mascota_id}",
        json={"sexo": "invalido"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422

    response = client.patch(
        f"/mascotas/{mascota_id}",
        json={"peso_kg": "-5"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422

    response = client.patch(
        f"/mascotas/{mascota_id}",
        json={"numero_chip": "123"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422

    response = client.patch(
        f"/mascotas/{mascota_id}",
        json={"numero_chip": "1234567890123456"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422


def test_mascota_con_fecha_de_nacimiento_futura_es_rechazada():
    reset_db()
    _, token = create_user_and_token()

    response = client.post(
        "/mascotas",
        json=payload_mascota_valida(
            fecha_nacimiento="2099-12-31",
        ),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422
    assert "no puede estar en el futuro" in response.text


def test_update_con_fecha_de_nacimiento_futura_es_rechazada():
    reset_db()
    _, token = create_user_and_token()
    mascota = client.post(
        "/mascotas",
        json=payload_mascota_valida(),
        headers={"Authorization": f"Bearer {token}"},
    )
    id_mascota = mascota.json()["id_mascota"]

    response = client.patch(
        f"/mascotas/{id_mascota}",
        json={"fecha_nacimiento": "2050-01-01"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422
