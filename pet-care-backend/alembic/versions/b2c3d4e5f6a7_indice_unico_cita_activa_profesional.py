"""indice unico parcial de cita activa por profesional y fecha

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-12-03 13:00:00.000000

Red de seguridad en base de datos contra doble reserva simultanea del mismo
profesional en el mismo horario mientras la cita siga activa.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "uq_cita_activa_profesional_fecha",
        "citas_veterinarias",
        ["id_profesional", "fecha_cita"],
        unique=True,
        postgresql_where=sa.text("estado IN ('programada', 'confirmada')"),
        sqlite_where=sa.text("estado IN ('programada', 'confirmada')"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_cita_activa_profesional_fecha", table_name="citas_veterinarias"
    )
