"""crear_tabla_vacunas

Revision ID: c3d4e5f6a7b8
Revises: b8c7d6e5f4a3
Create Date: 2026-09-17 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, None] = "b8c7d6e5f4a3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "vacunas",
        sa.Column("id_vacuna", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_mascota", sa.Integer(), nullable=False),
        sa.Column("id_recordatorio", sa.Integer(), nullable=True),
        sa.Column("nombre_vacuna", sa.String(length=100), nullable=False),
        sa.Column("fecha_aplicacion", sa.Date(), nullable=False),
        sa.Column("fecha_proxima_dosis", sa.Date(), nullable=True),
        sa.Column("numero_dosis", sa.Integer(), server_default="1", nullable=False),
        sa.Column("lote", sa.String(length=50), nullable=True),
        sa.Column("veterinario_nombre", sa.String(length=100), nullable=True),
        sa.Column(
            "fecha_creacion", sa.DateTime(), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["id_mascota"], ["mascotas.id_mascota"]),
        sa.ForeignKeyConstraint(
            ["id_recordatorio"], ["recordatorios.id_recordatorio"]
        ),
        sa.PrimaryKeyConstraint("id_vacuna"),
    )
    op.create_index(
        op.f("ix_vacunas_id_mascota"), "vacunas", ["id_mascota"], unique=False
    )
    op.create_index(
        op.f("ix_vacunas_id_recordatorio"),
        "vacunas",
        ["id_recordatorio"],
        unique=False,
    )
    op.create_index(
        op.f("ix_vacunas_id_vacuna"), "vacunas", ["id_vacuna"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_vacunas_id_vacuna"), table_name="vacunas")
    op.drop_index(op.f("ix_vacunas_id_recordatorio"), table_name="vacunas")
    op.drop_index(op.f("ix_vacunas_id_mascota"), table_name="vacunas")
    op.drop_table("vacunas")
