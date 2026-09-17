"""crear_tabla_productos

Revision ID: e1f2a3b4c5d6
Revises: c3d4e5f6a7b8
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e1f2a3b4c5d6"
down_revision: Union[str, None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "productos",
        sa.Column("id_producto", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_veterinaria", sa.Integer(), nullable=False),
        sa.Column("nombre_producto", sa.String(length=100), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("categoria", sa.String(length=30), nullable=True),
        sa.Column("precio_compra", sa.DECIMAL(precision=10, scale=2), nullable=False),
        sa.Column("precio_venta", sa.DECIMAL(precision=10, scale=2), nullable=False),
        sa.Column("stock", sa.Integer(), server_default="0", nullable=False),
        sa.Column("unidad_medida", sa.String(length=20), nullable=True),
        sa.Column("imagen_url", sa.Text(), nullable=True),
        sa.Column("activo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("fecha_creacion", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["id_veterinaria"], ["veterinarias.id_veterinaria"]),
        sa.PrimaryKeyConstraint("id_producto"),
    )
    op.create_index("ix_productos_id_producto", "productos", ["id_producto"], unique=False)
    op.create_index("ix_productos_id_veterinaria", "productos", ["id_veterinaria"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_productos_id_veterinaria", table_name="productos")
    op.drop_index("ix_productos_id_producto", table_name="productos")
    op.drop_table("productos")
