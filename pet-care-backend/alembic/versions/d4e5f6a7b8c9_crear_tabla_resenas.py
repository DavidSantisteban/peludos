"""crear tabla de resenas

Revision ID: d4e5f6a7b8c9
Revises: aa11bb22cc33
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, None] = "aa11bb22cc33"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "resenas",
        sa.Column("id_resena", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column("id_veterinaria", sa.Integer(), nullable=False),
        sa.Column("id_pedido", sa.Integer(), nullable=True),
        sa.Column("calificacion", sa.Integer(), nullable=False),
        sa.Column("comentario", sa.Text(), nullable=True),
        sa.Column("fecha_creacion", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("activo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.ForeignKeyConstraint(["id_pedido"], ["pedidos.id_pedido"]),
        sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id_usuario"]),
        sa.ForeignKeyConstraint(["id_veterinaria"], ["veterinarias.id_veterinaria"]),
        sa.PrimaryKeyConstraint("id_resena"),
    )
    op.create_index("ix_resenas_id_resena", "resenas", ["id_resena"], unique=False)
    op.create_index("ix_resenas_id_usuario", "resenas", ["id_usuario"], unique=False)
    op.create_index(
        "ix_resenas_id_veterinaria", "resenas", ["id_veterinaria"], unique=False
    )
    op.create_index("ix_resenas_id_pedido", "resenas", ["id_pedido"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_resenas_id_pedido", table_name="resenas")
    op.drop_index("ix_resenas_id_veterinaria", table_name="resenas")
    op.drop_index("ix_resenas_id_usuario", table_name="resenas")
    op.drop_index("ix_resenas_id_resena", table_name="resenas")
    op.drop_table("resenas")
