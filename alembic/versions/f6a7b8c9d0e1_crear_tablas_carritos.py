"""crear tablas de carritos

Revision ID: f6a7b8c9d0e1
Revises: e1f2a3b4c5d6
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f6a7b8c9d0e1"
down_revision: Union[str, None] = "e1f2a3b4c5d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "carrito_compras",
        sa.Column("id_carrito", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column("fecha_creacion", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("estado", sa.String(length=20), server_default="activo", nullable=False),
        sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id_usuario"]),
        sa.PrimaryKeyConstraint("id_carrito"),
    )
    op.create_index("ix_carrito_compras_id_carrito", "carrito_compras", ["id_carrito"], unique=False)
    op.create_index("ix_carrito_compras_id_usuario", "carrito_compras", ["id_usuario"], unique=False)

    op.create_table(
        "detalle_carrito",
        sa.Column("id_detalle_carrito", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_carrito", sa.Integer(), nullable=False),
        sa.Column("id_producto", sa.Integer(), nullable=False),
        sa.Column("cantidad", sa.Integer(), server_default="1", nullable=False),
        sa.Column("precio_unitario", sa.DECIMAL(precision=10, scale=2), nullable=False),
        sa.Column("subtotal", sa.DECIMAL(precision=10, scale=2), nullable=False),
        sa.ForeignKeyConstraint(["id_carrito"], ["carrito_compras.id_carrito"]),
        sa.ForeignKeyConstraint(["id_producto"], ["productos.id_producto"]),
        sa.PrimaryKeyConstraint("id_detalle_carrito"),
    )
    op.create_index("ix_detalle_carrito_id_detalle_carrito", "detalle_carrito", ["id_detalle_carrito"], unique=False)
    op.create_index("ix_detalle_carrito_id_carrito", "detalle_carrito", ["id_carrito"], unique=False)
    op.create_index("ix_detalle_carrito_id_producto", "detalle_carrito", ["id_producto"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_detalle_carrito_id_producto", table_name="detalle_carrito")
    op.drop_index("ix_detalle_carrito_id_carrito", table_name="detalle_carrito")
    op.drop_index("ix_detalle_carrito_id_detalle_carrito", table_name="detalle_carrito")
    op.drop_table("detalle_carrito")
    op.drop_index("ix_carrito_compras_id_usuario", table_name="carrito_compras")
    op.drop_index("ix_carrito_compras_id_carrito", table_name="carrito_compras")
    op.drop_table("carrito_compras")
