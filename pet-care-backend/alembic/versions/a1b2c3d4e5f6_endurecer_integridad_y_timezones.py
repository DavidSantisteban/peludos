"""endurecer integridad db y timezones

Revision ID: a1b2c3d4e5f6
Revises: f7a8b9c0d1e2
Create Date: 2026-12-03 12:00:00.000000

- UNIQUE en pedidos.id_carrito (evita pedidos duplicados del mismo carrito)
- CHECK constraints de dominio (productos, detalle_carrito, resenas, mascotas)
- Indice compuesto (id_veterinaria, fecha_cita) en citas_veterinarias
- Elimina indice redundante ix_profesionales_id_usuario
- Agrega vacunas.activo (soft-delete consistente con el resto del dominio)
- Migra columnas DateTime a DateTime(timezone=True) (UTC)
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "f7a8b9c0d1e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


COLUMNAS_DATETIME = (
    ("citas_veterinarias", "fecha_cita", False),
    ("citas_veterinarias", "fecha_creacion", False),
    ("recordatorios", "fecha_programada", False),
    ("recordatorios", "fecha_notificacion", True),
    ("recordatorios", "fecha_creacion", False),
    ("pedidos", "fecha_pedido", False),
    ("pedidos", "fecha_entrega", True),
    ("resenas", "fecha_creacion", False),
    ("mensajes", "fecha_envio", False),
    ("productos", "fecha_creacion", False),
    ("carrito_compras", "fecha_creacion", False),
    ("vacunas", "fecha_creacion", False),
)


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_pedidos_id_carrito", "pedidos", ["id_carrito"]
    )

    op.create_check_constraint(
        "ck_productos_stock_no_negativo", "productos", "stock >= 0"
    )
    op.create_check_constraint(
        "ck_productos_precio_compra_no_negativo",
        "productos",
        "precio_compra >= 0",
    )
    op.create_check_constraint(
        "ck_productos_precio_venta_no_negativo",
        "productos",
        "precio_venta >= 0",
    )
    op.create_check_constraint(
        "ck_detalle_carrito_cantidad_positiva",
        "detalle_carrito",
        "cantidad >= 1",
    )
    op.create_check_constraint(
        "ck_resenas_calificacion_rango",
        "resenas",
        "calificacion >= 1 AND calificacion <= 5",
    )
    op.create_check_constraint(
        "ck_mascotas_peso_positivo", "mascotas", "peso_kg > 0"
    )

    op.create_index(
        "ix_citas_veterinarias_vet_fecha",
        "citas_veterinarias",
        ["id_veterinaria", "fecha_cita"],
        unique=False,
    )

    op.drop_index("ix_profesionales_id_usuario", table_name="profesionales")

    op.add_column(
        "vacunas",
        sa.Column(
            "activo", sa.Boolean(), nullable=False, server_default=sa.true()
        ),
    )

    for tabla, columna, nullable in COLUMNAS_DATETIME:
        op.alter_column(
            tabla,
            columna,
            existing_type=sa.DateTime(timezone=False),
            type_=sa.DateTime(timezone=True),
            existing_nullable=nullable,
            postgresql_using=f"{columna} AT TIME ZONE 'UTC'",
        )


def downgrade() -> None:
    for tabla, columna, nullable in reversed(COLUMNAS_DATETIME):
        op.alter_column(
            tabla,
            columna,
            existing_type=sa.DateTime(timezone=True),
            type_=sa.DateTime(timezone=False),
            existing_nullable=nullable,
            postgresql_using=f"{columna} AT TIME ZONE 'UTC'",
        )

    op.drop_column("vacunas", "activo")

    op.create_index(
        "ix_profesionales_id_usuario",
        "profesionales",
        ["id_usuario"],
        unique=False,
    )

    op.drop_index(
        "ix_citas_veterinarias_vet_fecha", table_name="citas_veterinarias"
    )

    op.drop_constraint("ck_mascotas_peso_positivo", "mascotas", type_="check")
    op.drop_constraint(
        "ck_resenas_calificacion_rango", "resenas", type_="check"
    )
    op.drop_constraint(
        "ck_detalle_carrito_cantidad_positiva",
        "detalle_carrito",
        type_="check",
    )
    op.drop_constraint(
        "ck_productos_precio_venta_no_negativo", "productos", type_="check"
    )
    op.drop_constraint(
        "ck_productos_precio_compra_no_negativo", "productos", type_="check"
    )
    op.drop_constraint(
        "ck_productos_stock_no_negativo", "productos", type_="check"
    )

    op.drop_constraint("uq_pedidos_id_carrito", "pedidos", type_="unique")
