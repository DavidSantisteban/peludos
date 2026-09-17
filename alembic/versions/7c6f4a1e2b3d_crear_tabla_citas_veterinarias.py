"""crear_tabla_citas_veterinarias

Revision ID: 7c6f4a1e2b3d
Revises: 42dfe6cbd1e0
Create Date: 2026-09-16 19:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7c6f4a1e2b3d"
down_revision: Union[str, None] = "42dfe6cbd1e0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "citas_veterinarias",
        sa.Column("id_cita", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_mascota", sa.Integer(), nullable=False),
        sa.Column("id_profesional", sa.Integer(), nullable=False),
        sa.Column("id_veterinaria", sa.Integer(), nullable=False),
        sa.Column("fecha_cita", sa.DateTime(), nullable=False),
        sa.Column("motivo", sa.String(length=200), nullable=False),
        sa.Column("estado", sa.String(length=20), server_default="programada", nullable=False),
        sa.Column("notas", sa.Text(), nullable=True),
        sa.Column("fecha_creacion", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["id_mascota"], ["mascotas.id_mascota"]),
        sa.ForeignKeyConstraint(["id_profesional"], ["profesionales.id_profesional"]),
        sa.ForeignKeyConstraint(["id_veterinaria"], ["veterinarias.id_veterinaria"]),
        sa.PrimaryKeyConstraint("id_cita"),
    )
    op.create_index(op.f("ix_citas_veterinarias_id_cita"), "citas_veterinarias", ["id_cita"], unique=False)
    op.create_index(op.f("ix_citas_veterinarias_id_mascota"), "citas_veterinarias", ["id_mascota"], unique=False)
    op.create_index(op.f("ix_citas_veterinarias_id_profesional"), "citas_veterinarias", ["id_profesional"], unique=False)
    op.create_index(op.f("ix_citas_veterinarias_id_veterinaria"), "citas_veterinarias", ["id_veterinaria"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_citas_veterinarias_id_veterinaria"), table_name="citas_veterinarias")
    op.drop_index(op.f("ix_citas_veterinarias_id_profesional"), table_name="citas_veterinarias")
    op.drop_index(op.f("ix_citas_veterinarias_id_mascota"), table_name="citas_veterinarias")
    op.drop_index(op.f("ix_citas_veterinarias_id_cita"), table_name="citas_veterinarias")
    op.drop_table("citas_veterinarias")
