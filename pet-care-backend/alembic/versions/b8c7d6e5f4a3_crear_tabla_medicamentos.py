"""crear_tabla_medicamentos

Revision ID: b8c7d6e5f4a3
Revises: 9a1b2c3d4e5f
Create Date: 2026-09-17 14:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b8c7d6e5f4a3"
down_revision: Union[str, None] = "9a1b2c3d4e5f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "medicamentos",
        sa.Column("id_medicamento", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_mascota", sa.Integer(), nullable=False),
        sa.Column("id_recordatorio", sa.Integer(), nullable=True),
        sa.Column("nombre_medicamento", sa.String(length=100), nullable=False),
        sa.Column("dosis", sa.String(length=50), nullable=True),
        sa.Column("unidad_medida", sa.String(length=20), nullable=True),
        sa.Column("frecuencia_administracion", sa.String(length=50), nullable=True),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("fecha_fin", sa.Date(), nullable=True),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column("activo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.ForeignKeyConstraint(["id_mascota"], ["mascotas.id_mascota"]),
        sa.ForeignKeyConstraint(
            ["id_recordatorio"], ["recordatorios.id_recordatorio"]
        ),
        sa.PrimaryKeyConstraint("id_medicamento"),
    )
    op.create_index(
        op.f("ix_medicamentos_id_mascota"),
        "medicamentos",
        ["id_mascota"],
        unique=False,
    )
    op.create_index(
        op.f("ix_medicamentos_id_recordatorio"),
        "medicamentos",
        ["id_recordatorio"],
        unique=False,
    )
    op.create_index(
        op.f("ix_medicamentos_id_medicamento"),
        "medicamentos",
        ["id_medicamento"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_medicamentos_id_medicamento"), table_name="medicamentos")
    op.drop_index(op.f("ix_medicamentos_id_recordatorio"), table_name="medicamentos")
    op.drop_index(op.f("ix_medicamentos_id_mascota"), table_name="medicamentos")
    op.drop_table("medicamentos")
