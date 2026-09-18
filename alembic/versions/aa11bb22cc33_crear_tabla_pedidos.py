"""crear tabla de pedidos

Revision ID: aa11bb22cc33
Revises: f6a7b8c9d0e1
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "aa11bb22cc33"
down_revision: Union[str, None] = "f6a7b8c9d0e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "pedidos",
        sa.Column("id_pedido", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column("id_veterinaria", sa.Integer(), nullable=False),
        sa.Column("id_carrito", sa.Integer(), nullable=False),
        sa.Column("fecha_pedido", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("total", sa.DECIMAL(precision=10, scale=2), nullable=False),
        sa.Column("estado_pedido", sa.String(length=30), server_default="pendiente", nullable=False),
        sa.Column("metodo_pago", sa.String(length=30), nullable=True),
        sa.Column("direccion_entrega", sa.Text(), nullable=False),
        sa.Column("notas", sa.Text(), nullable=True),
        sa.Column("fecha_entrega", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id_usuario"]),
        sa.ForeignKeyConstraint(["id_veterinaria"], ["veterinarias.id_veterinaria"]),
        sa.ForeignKeyConstraint(["id_carrito"], ["carrito_compras.id_carrito"]),
        sa.PrimaryKeyConstraint("id_pedido"),
    )
    op.create_index("ix_pedidos_id_pedido", "pedidos", ["id_pedido"], unique=False)
    op.create_index("ix_pedidos_id_usuario", "pedidos", ["id_usuario"], unique=False)
    op.create_index("ix_pedidos_id_veterinaria", "pedidos", ["id_veterinaria"], unique=False)
    op.create_index("ix_pedidos_id_carrito", "pedidos", ["id_carrito"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_pedidos_id_carrito", table_name="pedidos")
    op.drop_index("ix_pedidos_id_veterinaria", table_name="pedidos")
    op.drop_index("ix_pedidos_id_usuario", table_name="pedidos")
    op.drop_index("ix_pedidos_id_pedido", table_name="pedidos")
    op.drop_table("pedidos")
