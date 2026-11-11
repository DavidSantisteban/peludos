"""Gestion de pedidos: profesional despacha el de su veterinaria, admin supervisa."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.crud.carrito_compra import create_carrito
from app.crud.detalle_carrito import create_detalle
from app.crud.producto import create_producto
from app.crud.profesional import create_profesional
from app.crud.usuario import create_usuario
from app.crud.veterinaria import create_veterinaria
from app.database import Base, get_db
from app.main import app
from app.schemas.carrito_compra import CarritoCompraCreate
from app.schemas.producto import ProductoCreate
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


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def create_user(email: str, rol: str = "cliente") -> str:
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
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return token


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def crear_gestor(email: str, id_veterinaria: int) -> str:
    """Cuenta con rol 'gestor' + ficha vinculada a la veterinaria."""
    db = TestingSessionLocal()
    from app.crud.gestor_veterinaria import create_gestor
    from app.schemas.gestor_veterinaria import GestorVeterinariaCreate

    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo=email.split("@")[0],
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    usuario.rol = "gestor"
    db.flush()
    ficha = create_gestor(
        db,
        GestorVeterinariaCreate(
            id_veterinaria=id_veterinaria,
            nombre_completo="Rocio Encargada",
        ),
    )
    ficha.id_usuario = usuario.id_usuario
    db.commit()
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return token


def crear_profesional(email: str, id_veterinaria: int) -> str:
    """Cuenta con rol 'profesional' + ficha vinculada a la veterinaria."""
    db = TestingSessionLocal()
    usuario = create_usuario(
        db,
        UsuarioCreate(
            nombre_completo=email.split("@")[0],
            correo_electronico=email,
            contrasena="secret123",
        ),
    )
    usuario.rol = "profesional"
    db.flush()
    ficha = create_profesional(
        db,
        ProfesionalCreate(
            id_veterinaria=id_veterinaria,
            nombre_completo="Dra. Ana Vet",
            especialidad="medicina general",
            numero_registro_profesional="REG-900",
        ),
    )
    ficha.id_usuario = usuario.id_usuario
    db.commit()
    token = create_access_token({"sub": str(usuario.id_usuario)})
    db.close()
    return token


def crear_veterinaria_con_producto(
    email_sufijo: str, stock: int = 8
) -> tuple[int, int]:
    """Veterinaria + producto propios. Devuelve (id_veterinaria, id_producto)."""
    db = TestingSessionLocal()
    veterinaria = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial=f"Veterinaria Gestion {email_sufijo}",
            direccion="Av. Principal 123",
            telefono="555123456",
        ),
    )
    producto = create_producto(
        db,
        ProductoCreate(
            id_veterinaria=veterinaria.id_veterinaria,
            nombre_producto="Alimento premium",
            precio_compra=Decimal("10.00"),
            precio_venta=Decimal("15.90"),
            stock=stock,
        ),
    )
    ids = (veterinaria.id_veterinaria, producto.id_producto)
    db.close()
    return ids


def crear_pedido(token: str, id_veterinaria: int, id_producto: int) -> int:
    """Pedido pendiente de la veterinaria dada. Devuelve el id del pedido."""
    id_carrito = client.post("/carritos", json={}, headers=auth(token)).json()[
        "id_carrito"
    ]
    response = client.post(
        f"/carritos/{id_carrito}/detalles",
        json={"id_producto": id_producto, "cantidad": 2},
        headers=auth(token),
    )
    assert response.status_code == 201

    pedido = client.post(
        "/pedidos",
        json={
            "id_carrito": id_carrito,
            "id_veterinaria": id_veterinaria,
            "metodo_pago": "efectivo",
            "direccion_entrega": "Calle 10 #20-30",
        },
        headers=auth(token),
    )
    assert pedido.status_code == 201
    return pedido.json()["id_pedido"]


def test_profesional_despacha_pedido_de_su_veterinaria():
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("central")
    token_cliente = create_user("cliente-despacho@test.com")
    token_pro = crear_profesional("pro-central@test.com", id_vet)
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "confirmado"},
        headers=auth(token_pro),
    )
    assert response.status_code == 200
    assert response.json()["estado_pedido"] == "confirmado"


def test_profesional_de_otra_veterinaria_no_despacha():
    reset_db()
    id_vet_a, id_prod_a = crear_veterinaria_con_producto("a")
    token_cliente = create_user("cliente-otro@test.com")
    id_pedido = crear_pedido(token_cliente, id_vet_a, id_prod_a)

    db = TestingSessionLocal()
    vet_b = create_veterinaria(
        db,
        VeterinariaCreate(
            nombre_comercial="Veterinaria Otra",
            direccion="Calle Sola 1",
            telefono="555000111",
        ),
    )
    id_vet_b = vet_b.id_veterinaria
    db.close()
    token_pro_otra = crear_profesional("pro-otra@test.com", id_vet_b)

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "confirmado"},
        headers=auth(token_pro_otra),
    )
    assert response.status_code == 403
    # y el pedido sigue pendiente
    estado = client.get(f"/pedidos/{id_pedido}", headers=auth(token_cliente)).json()
    assert estado["estado_pedido"] == "pendiente"


def test_profesional_sin_ficha_no_despacha():
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("sin-ficha")
    token_cliente = create_user("cliente-sinficha@test.com")
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    # usuario con rol profesional pero sin ficha vinculada
    token_pro = create_user("pro-sinficha@test.com", rol="profesional")

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "confirmado"},
        headers=auth(token_pro),
    )
    assert response.status_code == 403


def test_gestor_despacha_estados_de_su_veterinaria():
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("gestor-estados")
    token_cliente = create_user("cliente-gestor-estados@test.com")
    token_gestor = crear_gestor("gestor-estados@test.com", id_vet)
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "confirmado"},
        headers=auth(token_gestor),
    )
    assert response.status_code == 200
    assert response.json()["estado_pedido"] == "confirmado"

    # y el admin del sistema ya no despacha: 403
    token_admin = create_user("admin-gestion@test.com", rol="administrador")
    assert (
        client.patch(
            f"/pedidos/{id_pedido}/estado",
            json={"estado_pedido": "procesando"},
            headers=auth(token_admin),
        ).status_code
        == 403
    )


def test_transicion_invalida_sigue_en_400():
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("invalida")
    token_cliente = create_user("cliente-invalida@test.com")
    token_pro = crear_profesional("pro-invalida@test.com", id_vet)
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "enviado"},
        headers=auth(token_pro),
    )
    assert response.status_code == 400
    assert "confirmado" in response.json()["detail"]


def test_profesional_cancela_y_stock_se_repone():
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("cancela", stock=8)
    token_cliente = create_user("cliente-cancela@test.com")
    token_pro = crear_profesional("pro-cancela@test.com", id_vet)
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    # al crear el pedido el stock descontó 2: de 8 a 6
    antes = client.get(f"/productos/{id_prod}", headers=auth(token_pro)).json()
    assert antes["stock"] == 6

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "cancelado"},
        headers=auth(token_pro),
    )
    assert response.status_code == 200
    despues = client.get(f"/productos/{id_prod}", headers=auth(token_pro)).json()
    assert despues["stock"] == 8


def test_mi_veterinaria_devuelve_solo_pedidos_de_su_veterinaria():
    reset_db()
    id_vet_a, id_prod_a = crear_veterinaria_con_producto("a2")
    id_vet_b, id_prod_b = crear_veterinaria_con_producto("b2")
    token_pro = crear_profesional("pro-mias@test.com", id_vet_a)
    token_cliente_a = create_user("cliente-a2@test.com")
    token_cliente_b = create_user("cliente-b2@test.com")

    pedido_a = crear_pedido(token_cliente_a, id_vet_a, id_prod_a)
    pedido_b = crear_pedido(token_cliente_b, id_vet_b, id_prod_b)

    response = client.get("/pedidos/mi-veterinaria", headers=auth(token_pro))
    assert response.status_code == 200
    ids = [p["id_pedido"] for p in response.json()]
    assert pedido_a in ids
    assert pedido_b not in ids
    # es lo mismo que el cliente ve en /pedidos, pero filtrado por veterinaria
    ids_b = [p["id_pedido"] for p in client.get("/pedidos", headers=auth(token_cliente_b)).json()]
    assert pedido_b in ids_b


def test_mi_veterinaria_ruta_sin_pisar_detalle():
    """La ruta literal /pedidos/mi-veterinaria no la captura GET /{id_pedido}."""
    reset_db()
    token_pro = create_user("pro-ruta@test.com", rol="profesional")
    # sin ficha: debe dar 404 por ficha faltante, no parsear 'mi-veterinaria' como id
    response = client.get("/pedidos/mi-veterinaria", headers=auth(token_pro))
    assert response.status_code == 404
    assert "ficha" in response.json()["detail"]


def test_todos_para_admin_y_403_para_el_resto():
    reset_db()
    id_vet_a, id_prod_a = crear_veterinaria_con_producto("t1")
    id_vet_b, id_prod_b = crear_veterinaria_con_producto("t3")
    token_cliente_a = create_user("cliente-t1@test.com")
    token_cliente_b = create_user("cliente-t3@test.com")
    pedido_a = crear_pedido(token_cliente_a, id_vet_a, id_prod_a)
    pedido_b = crear_pedido(token_cliente_b, id_vet_b, id_prod_b)

    token_admin = create_user("admin-todos@test.com", rol="administrador")
    response = client.get("/pedidos/todos", headers=auth(token_admin))
    assert response.status_code == 200
    ids = [p["id_pedido"] for p in response.json()]
    assert {pedido_a, pedido_b}.issubset(set(ids))

    # no-admin no tiene supervision global
    token_pro = crear_profesional("pro-todos@test.com", id_vet_a)
    assert client.get("/pedidos/todos", headers=auth(token_pro)).status_code == 403
    assert client.get("/pedidos/todos", headers=auth(token_cliente_a)).status_code == 403
    token_gestor = crear_gestor("gestor-todos@test.com", id_vet_a)
    assert client.get("/pedidos/todos", headers=auth(token_gestor)).status_code == 403


# ---- cliente sobre su propio pedido ----
# El cliente cancela mientras la veterinaria no prepara el pedido y
# confirma la recepcion cuando llega. La entrega la cierra quien recibe.


def test_cliente_cancela_pedido_pendiente_y_stock_se_repone():
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("cli-cancel", stock=8)
    token_cliente = create_user("cliente-cancela-propio@test.com")
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    # al crear el pedido el stock desconto 2: de 8 a 6
    antes = client.get(f"/productos/{id_prod}", headers=auth(token_cliente)).json()
    assert antes["stock"] == 6

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "cancelado"},
        headers=auth(token_cliente),
    )
    assert response.status_code == 200
    assert response.json()["estado_pedido"] == "cancelado"
    despues = client.get(f"/productos/{id_prod}", headers=auth(token_cliente)).json()
    assert despues["stock"] == 8


def test_cliente_cancela_pedido_confirmado():
    """Confirmado = aceptado pero todavia en preparacion: el cliente puede."""
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("cli-conf")
    token_cliente = create_user("cliente-confirma-cancel@test.com")
    token_pro = crear_profesional("pro-cli-cancel@test.com", id_vet)
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    assert client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "confirmado"},
        headers=auth(token_pro),
    ).status_code == 200

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "cancelado"},
        headers=auth(token_cliente),
    )
    assert response.status_code == 200
    assert response.json()["estado_pedido"] == "cancelado"


def test_cliente_no_cancela_pedido_en_proceso():
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("cli-proceso")
    token_cliente = create_user("cliente-proceso@test.com")
    token_pro = crear_profesional("pro-proceso@test.com", id_vet)
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    # el pro confirma y pasa a preparacion
    assert client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "confirmado"},
        headers=auth(token_pro),
    ).status_code == 200
    assert client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "procesando"},
        headers=auth(token_pro),
    ).status_code == 200

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "cancelado"},
        headers=auth(token_cliente),
    )
    assert response.status_code == 400
    # el pedido sigue en su estado
    estado = client.get(f"/pedidos/{id_pedido}", headers=auth(token_cliente)).json()
    assert estado["estado_pedido"] == "procesando"


def test_cliente_confirma_recepcion_de_enviado():
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("cli-entrega")
    token_cliente = create_user("cliente-entrega@test.com")
    token_pro = crear_profesional("pro-entrega@test.com", id_vet)
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    # el profesional despacha hasta enviado
    for estado in ("confirmado", "procesando", "enviado"):
        assert client.patch(
            f"/pedidos/{id_pedido}/estado",
            json={"estado_pedido": estado},
            headers=auth(token_pro),
        ).status_code == 200

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "entregado"},
        headers=auth(token_cliente),
    )
    assert response.status_code == 200
    assert response.json()["estado_pedido"] == "entregado"


def test_cliente_no_entrega_antes_de_enviado():
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("cli-pre-entrega")
    token_cliente = create_user("cliente-pre-entrega@test.com")
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "entregado"},
        headers=auth(token_cliente),
    )
    assert response.status_code == 400


def test_profesional_no_marca_entregado():
    """La entrega la cierra el cliente, no quien despacha."""
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("pro-no-entrega")
    token_cliente = create_user("cliente-pro-no-entrega@test.com")
    token_pro = crear_profesional("pro-no-entrega@test.com", id_vet)
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    for estado in ("confirmado", "procesando", "enviado"):
        assert client.patch(
            f"/pedidos/{id_pedido}/estado",
            json={"estado_pedido": estado},
            headers=auth(token_pro),
        ).status_code == 200

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "entregado"},
        headers=auth(token_pro),
    )
    assert response.status_code == 400
    # sigue enviado: esperando la confirmacion del cliente
    estado = client.get(f"/pedidos/{id_pedido}", headers=auth(token_cliente)).json()
    assert estado["estado_pedido"] == "enviado"


def test_gestor_despacha_y_el_cliente_confirma_recepcion():
    """La clinica despacha hasta enviado; el cliente que recibio el
    paquete confirma la entrega. Nadie mas cierra el ciclo."""
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("gestor-entrega")
    token_cliente = create_user("cliente-gestor-entrega@test.com")
    token_gestor = crear_gestor("gestor-entrega@test.com", id_vet)
    id_pedido = crear_pedido(token_cliente, id_vet, id_prod)

    for estado in ("confirmado", "procesando", "enviado"):
        response = client.patch(
            f"/pedidos/{id_pedido}/estado",
            json={"estado_pedido": estado},
            headers=auth(token_gestor),
        )
        assert response.status_code == 200

    # el gestor no marca la entrega
    assert (
        client.patch(
            f"/pedidos/{id_pedido}/estado",
            json={"estado_pedido": "entregado"},
            headers=auth(token_gestor),
        ).status_code
        == 400
    )

    # el cliente que lo recibio, si
    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "entregado"},
        headers=auth(token_cliente),
    )
    assert response.status_code == 200
    assert response.json()["estado_pedido"] == "entregado"


def test_cliente_no_toca_pedido_ajeno():
    reset_db()
    id_vet, id_prod = crear_veterinaria_con_producto("ajeno")
    token_cliente_a = create_user("cliente-ajeno-a@test.com")
    token_cliente_b = create_user("cliente-ajeno-b@test.com")
    id_pedido = crear_pedido(token_cliente_a, id_vet, id_prod)

    response = client.patch(
        f"/pedidos/{id_pedido}/estado",
        json={"estado_pedido": "cancelado"},
        headers=auth(token_cliente_b),
    )
    assert response.status_code == 404
    # el pedido sigue pendiente
    estado = client.get(f"/pedidos/{id_pedido}", headers=auth(token_cliente_a)).json()
    assert estado["estado_pedido"] == "pendiente"
