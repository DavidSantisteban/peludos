"""crear_tabla_mensajes

Revision ID: a7b8c9d0e1f2
Revises: d4e5f6a7b8c9
Create Date: 2026-09-18 08:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, None] = "d4e5f6a7b8c9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "mensajes",
        sa.Column("id_mensaje", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_usuario_remitente", sa.Integer(), nullable=False),
        sa.Column("id_usuario_destinatario", sa.Integer(), nullable=False),
        sa.Column("id_veterinaria", sa.Integer(), nullable=True),
        sa.Column("id_cita", sa.Integer(), nullable=True),
        sa.Column("contenido", sa.Text(), nullable=False),
        sa.Column("leido", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("fecha_envio", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["id_usuario_remitente"], ["usuarios.id_usuario"]),
        sa.ForeignKeyConstraint(["id_usuario_destinatario"], ["usuarios.id_usuario"]),
        sa.ForeignKeyConstraint(["id_veterinaria"], ["veterinarias.id_veterinaria"]),
        sa.ForeignKeyConstraint(["id_cita"], ["citas_veterinarias.id_cita"]),
        sa.PrimaryKeyConstraint("id_mensaje"),
    )
    op.create_index(op.f("ix_mensajes_id_mensaje"), "mensajes", ["id_mensaje"], unique=False)
    op.create_index(op.f("ix_mensajes_id_usuario_remitente"), "mensajes", ["id_usuario_remitente"], unique=False)
    op.create_index(op.f("ix_mensajes_id_usuario_destinatario"), "mensajes", ["id_usuario_destinatario"], unique=False)
    op.create_index(op.f("ix_mensajes_id_veterinaria"), "mensajes", ["id_veterinaria"], unique=False)
    op.create_index(op.f("ix_mensajes_id_cita"), "mensajes", ["id_cita"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_mensajes_id_cita"), table_name="mensajes")
    op.drop_index(op.f("ix_mensajes_id_veterinaria"), table_name="mensajes")
    op.drop_index(op.f("ix_mensajes_id_usuario_destinatario"), table_name="mensajes")
    op.drop_index(op.f("ix_mensajes_id_usuario_remitente"), table_name="mensajes")
    op.drop_index(op.f("ix_mensajes_id_mensaje"), table_name="mensajes")
    op.drop_table("mensajes")
