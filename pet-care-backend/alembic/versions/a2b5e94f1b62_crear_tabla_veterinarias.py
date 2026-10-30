"""crear_tabla_veterinarias

Revision ID: a2b5e94f1b62
Revises: b52f7fdaadd8
Create Date: 2026-09-15 20:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a2b5e94f1b62'
down_revision: Union[str, None] = 'b52f7fdaadd8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('veterinarias',
    sa.Column('id_veterinaria', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('nombre_comercial', sa.String(length=100), nullable=False),
    sa.Column('direccion', sa.Text(), nullable=False),
    sa.Column('telefono', sa.String(length=20), nullable=False),
    sa.Column('correo_electronico', sa.String(length=100), nullable=True),
    sa.Column('horario_atencion', sa.String(length=100), nullable=True),
    sa.Column('latitud', sa.DECIMAL(precision=10, scale=8), nullable=True),
    sa.Column('longitud', sa.DECIMAL(precision=11, scale=8), nullable=True),
    sa.Column('calificacion_promedio', sa.DECIMAL(precision=3, scale=2), nullable=False),
    sa.Column('activo', sa.Boolean(), nullable=False),
    sa.PrimaryKeyConstraint('id_veterinaria')
    )
    op.create_index(op.f('ix_veterinarias_id_veterinaria'), 'veterinarias', ['id_veterinaria'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_veterinarias_id_veterinaria'), table_name='veterinarias')
    op.drop_table('veterinarias')
