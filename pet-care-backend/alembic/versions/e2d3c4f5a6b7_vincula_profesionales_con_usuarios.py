"""vincula profesionales con cuentas de usuario

Revision ID: e2d3c4f5a6b7
Revises: c1f2a3b4d5e6
Create Date: 2026-11-06 18:00:00.000000

Agrega profesionales.id_usuario: la ficha del profesional queda vinculada a
una cuenta de login (rol 'profesional'). Nullable porque el admin crea la
cuenta despues de crear la ficha. Unique porque una cuenta solo puede
pertenecer a una ficha.

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e2d3c4f5a6b7"
down_revision: Union[str, None] = "c1f2a3b4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "profesionales",
        sa.Column("id_usuario", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_profesionales_id_usuario_usuarios",
        "profesionales",
        "usuarios",
        ["id_usuario"],
        ["id_usuario"],
    )
    op.create_index(
        "ix_profesionales_id_usuario", "profesionales", ["id_usuario"]
    )
    op.create_unique_constraint(
        "uq_profesionales_id_usuario", "profesionales", ["id_usuario"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_profesionales_id_usuario", "profesionales", type_="unique")
    op.drop_index("ix_profesionales_id_usuario", table_name="profesionales")
    op.drop_constraint(
        "fk_profesionales_id_usuario_usuarios",
        "profesionales",
        type_="foreignkey",
    )
    op.drop_column("profesionales", "id_usuario")
