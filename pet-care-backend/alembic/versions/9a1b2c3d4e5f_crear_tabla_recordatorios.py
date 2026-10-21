"""crear_tabla_recordatorios

Revision ID: 9a1b2c3d4e5f
Revises: 7c6f4a1e2b3d
Create Date: 2026-09-16 20:22:17.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9a1b2c3d4e5f"
down_revision: Union[str, None] = "7c6f4a1e2b3d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "recordatorios",
        sa.Column("id_recordatorio", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_mascota", sa.Integer(), nullable=False),
        sa.Column("titulo", sa.String(length=100), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("tipo", sa.String(length=30), nullable=False),
        sa.Column("fecha_programada", sa.DateTime(), nullable=False),
        sa.Column("frecuencia", sa.String(length=20), nullable=True),
        sa.Column("notificado", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("fecha_notificacion", sa.DateTime(), nullable=True),
        sa.Column("activo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "fecha_creacion", sa.DateTime(), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["id_mascota"], ["mascotas.id_mascota"]),
        sa.PrimaryKeyConstraint("id_recordatorio"),
    )
    op.create_index(
        op.f("ix_recordatorios_id_mascota"),
        "recordatorios",
        ["id_mascota"],
        unique=False,
    )
    op.create_index(
        op.f("ix_recordatorios_id_recordatorio"),
        "recordatorios",
        ["id_recordatorio"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_recordatorios_id_recordatorio"), table_name="recordatorios")
    op.drop_index(op.f("ix_recordatorios_id_mascota"), table_name="recordatorios")
    op.drop_table("recordatorios")
