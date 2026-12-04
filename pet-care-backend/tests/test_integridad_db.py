from datetime import date, datetime, timezone
from decimal import Decimal
import tempfile
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.database import Base
from app.models.carrito_compra import CarritoCompra
from app.models.cita_veterinaria import CitaVeterinaria
from app.models.detalle_carrito import DetalleCarrito
from app.models.mascota import Mascota
from app.models.mensaje import Mensaje
from app.models.pedido import Pedido
from app.models.producto import Producto
from app.models.recordatorio import Recordatorio
from app.models.resena import Resena
from app.models.usuario import Usuario
from app.models.vacuna import Vacuna
from app.models.veterinaria import Veterinaria


engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def _crear_usuario_y_vet(db):
    usuario = Usuario(
        nombre_completo="Tester Integridad",
        correo_electronico="integridad@test.com",
        contrasena_hash=hash_password("secret123"),
        rol="cliente",
        activo=True,
    )
    vet = Veterinaria(
        nombre_comercial="Vet Integridad",
        direccion="Calle 1",
        telefono="555000111",
        activo=True,
    )
    db.add_all([usuario, vet])
    db.commit()
    db.refresh(usuario)
    db.refresh(vet)
    return usuario, vet


def test_pedido_rechaza_id_carrito_duplicado_en_db():
    reset_db()
    db = TestingSessionLocal()
    try:
        usuario, vet = _crear_usuario_y_vet(db)
        carrito = CarritoCompra(id_usuario=usuario.id_usuario, estado="comprado")
        db.add(carrito)
        db.commit()
        db.refresh(carrito)

        pedido1 = Pedido(
            id_usuario=usuario.id_usuario,
            id_veterinaria=vet.id_veterinaria,
            id_carrito=carrito.id_carrito,
            total=Decimal("10.00"),
            direccion_entrega="Calle 1",
        )
        pedido2 = Pedido(
            id_usuario=usuario.id_usuario,
            id_veterinaria=vet.id_veterinaria,
            id_carrito=carrito.id_carrito,
            total=Decimal("10.00"),
            direccion_entrega="Calle 2",
        )
        db.add(pedido1)
        db.commit()

        db.add(pedido2)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
    finally:
        db.close()


def test_check_constraints_productos_detalle_resena_mascota():
    reset_db()
    db = TestingSessionLocal()
    try:
        usuario, vet = _crear_usuario_y_vet(db)

        # stock < 0
        db.add(
            Producto(
                id_veterinaria=vet.id_veterinaria,
                nombre_producto="Croquetas",
                precio_compra=Decimal("5.00"),
                precio_venta=Decimal("10.00"),
                stock=-1,
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        # precio_venta < 0
        db.add(
            Producto(
                id_veterinaria=vet.id_veterinaria,
                nombre_producto="Croquetas",
                precio_compra=Decimal("5.00"),
                precio_venta=Decimal("-1.00"),
                stock=5,
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        # producto valido + carrito para probar detalle_carrito.cantidad < 1
        prod = Producto(
            id_veterinaria=vet.id_veterinaria,
            nombre_producto="Collar",
            precio_compra=Decimal("5.00"),
            precio_venta=Decimal("10.00"),
            stock=5,
        )
        car = CarritoCompra(id_usuario=usuario.id_usuario, estado="activo")
        db.add_all([prod, car])
        db.commit()
        db.refresh(prod)
        db.refresh(car)

        db.add(
            DetalleCarrito(
                id_carrito=car.id_carrito,
                id_producto=prod.id_producto,
                cantidad=0,
                precio_unitario=Decimal("10.00"),
                subtotal=Decimal("0.00"),
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        # resena.calificacion fuera de 1..5
        db.add(
            Resena(
                id_usuario=usuario.id_usuario,
                id_veterinaria=vet.id_veterinaria,
                calificacion=6,
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        # mascota.peso_kg <= 0
        db.add(
            Mascota(
                id_usuario=usuario.id_usuario,
                nombre="Max",
                especie="perro",
                raza="mestizo",
                sexo="macho",
                fecha_nacimiento=date(2022, 1, 1),
                peso_kg=Decimal("0.00"),
                color_mascota="negro",
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
    finally:
        db.close()


def test_columnas_datetime_tienen_timezone_y_citas_tiene_indice_compuesto():
    columnas_tz = [
        (CitaVeterinaria, "fecha_cita"),
        (CitaVeterinaria, "fecha_creacion"),
        (Recordatorio, "fecha_programada"),
        (Recordatorio, "fecha_notificacion"),
        (Recordatorio, "fecha_creacion"),
        (Pedido, "fecha_pedido"),
        (Pedido, "fecha_entrega"),
        (Resena, "fecha_creacion"),
        (Mensaje, "fecha_envio"),
        (Producto, "fecha_creacion"),
        (CarritoCompra, "fecha_creacion"),
        (Vacuna, "fecha_creacion"),
    ]
    for modelo, campo in columnas_tz:
        col = modelo.__table__.columns[campo]
        assert col.type.timezone is True, f"{modelo.__tablename__}.{campo} debe tener timezone=True"

    nombres_indices = {idx.name for idx in CitaVeterinaria.__table__.indexes}
    assert "ix_citas_veterinarias_vet_fecha" in nombres_indices


def test_migracion_c1f2a3b4d5e6_fusiona_cantidades_sin_perderlas_y_limpia_carritos_duplicados():
    """Ejecuta upgrade() de c1f2a3b4d5e6 sobre SQLite temporal con filas duplicadas
    para verificar que suma cantidades antes de borrar y limpia carritos activos repetidos."""
    import importlib.util
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    mig_path = Path("alembic/versions/c1f2a3b4d5e6_integridad_carritos_pedidos.py")
    spec = importlib.util.spec_from_file_location("mig_c1f2", mig_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "mig_test.db"
        eng = create_engine(f"sqlite:///{db_path}")
        with eng.begin() as conn:
            conn.execute(
                text(
                    "CREATE TABLE carrito_compras ("
                    "id_carrito INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "id_usuario INTEGER NOT NULL, "
                    "estado VARCHAR(20) NOT NULL DEFAULT 'activo')"
                )
            )
            conn.execute(
                text(
                    "CREATE TABLE detalle_carrito ("
                    "id_detalle_carrito INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "id_carrito INTEGER NOT NULL, "
                    "id_producto INTEGER NOT NULL, "
                    "cantidad INTEGER NOT NULL DEFAULT 1, "
                    "precio_unitario NUMERIC(10, 2) NOT NULL, "
                    "subtotal NUMERIC(10, 2) NOT NULL)"
                )
            )
            # Dos carritos activos para el mismo usuario
            conn.execute(
                text("INSERT INTO carrito_compras (id_carrito, id_usuario, estado) VALUES (1, 1, 'activo')")
            )
            conn.execute(
                text("INSERT INTO carrito_compras (id_carrito, id_usuario, estado) VALUES (2, 1, 'activo')")
            )
            # Dos lineas duplicadas del mismo producto en el carrito 2 (cantidades 2 y 3 -> debe quedar 5)
            conn.execute(
                text(
                    "INSERT INTO detalle_carrito (id_detalle_carrito, id_carrito, id_producto, cantidad, precio_unitario, subtotal) "
                    "VALUES (10, 2, 1, 2, 10.00, 20.00)"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO detalle_carrito (id_detalle_carrito, id_carrito, id_producto, cantidad, precio_unitario, subtotal) "
                    "VALUES (11, 2, 1, 3, 10.00, 30.00)"
                )
            )

            ctx = MigrationContext.configure(conn)
            with Operations.context(ctx):
                mod.upgrade()

            filas_detalle = conn.execute(
                text(
                    "SELECT id_detalle_carrito, cantidad, subtotal FROM detalle_carrito WHERE id_carrito = 2"
                )
            ).fetchall()
            assert len(filas_detalle) == 1
            assert filas_detalle[0][1] == 5
            assert Decimal(str(filas_detalle[0][2])) == Decimal("50.00")

            carritos = conn.execute(
                text(
                    "SELECT id_carrito, estado FROM carrito_compras WHERE id_usuario = 1 ORDER BY id_carrito"
                )
            ).fetchall()
            assert carritos == [(1, "abandonado"), (2, "activo")]

        eng.dispose()
