"""crear_tabla_gestores_veterinaria

Revision ID: f7a8b9c0d1e2
Revises: b8c9d0e1f2a3
Create Date: 2026-11-11 15:00:00.000000

Nuevo rol 'gestor': encargado o recepcion de una veterinaria. La ficha
sigue el patron de 'profesionales' (id_usuario nullable: la ficha existe
aunque el admin del sistema aun no le haya creado una cuenta; una cuenta
solo puede estar vinculada a una ficha). El admin del sistema crea la
veterinaria y su primer gestor; la operacion de la clinica vive en el
gestor.

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f7a8b9c0d1e2"
down_revision: Union[str, None] = "b8c9d0e1f2a3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "gestores_veterinaria",
        sa.Column("id_gestor", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_veterinaria", sa.Integer(), nullable=False),
        sa.Column("id_usuario", sa.Integer(), nullable=True),
        sa.Column("nombre_completo", sa.String(length=100), nullable=False),
        sa.Column("telefono", sa.String(length=20), nullable=True),
        sa.Column("correo_electronico", sa.String(length=100), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["id_veterinaria"], ["veterinarias.id_veterinaria"]),
        sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id_usuario"]),
        sa.PrimaryKeyConstraint("id_gestor"),
    )
    op.create_index(
        op.f("ix_gestores_veterinaria_id_gestor"), "gestores_veterinaria", ["id_gestor"], unique=False
    )
    op.create_index(
        op.f("ix_gestores_veterinaria_id_veterinaria"),
        "gestores_veterinaria",
        ["id_veterinaria"],
        unique=False,
    )
    op.create_index(
        op.f("ix_gestores_veterinaria_id_usuario"),
        "gestores_veterinaria",
        ["id_usuario"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_gestores_veterinaria_id_usuario"), table_name="gestores_veterinaria")
    op.drop_index(op.f("ix_gestores_veterinaria_id_veterinaria"), table_name="gestores_veterinaria")
    op.drop_index(op.f("ix_gestores_veterinaria_id_gestor"), table_name="gestores_veterinaria")
    op.drop_table("gestores_veterinaria")
