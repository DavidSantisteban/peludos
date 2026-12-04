"""una resena activa por pedido

Revision ID: b8c9d0e1f2a3
Revises: e2d3c4f5a6b7
Create Date: 2026-11-10 20:30:00.000000

Regla de negocio: un usuario no puede reseñar dos veces el mismo pedido.
Se crea el índice único parcial uq_resena_activa_por_pedido
(id_usuario, id_pedido) WHERE id_pedido IS NOT NULL AND activo: las
reseñas sin pedido no se limitan y desactivar una reseña libera el
pedido para reseñar de nuevo. La validación HTTP vive en el router de
resenas; el índice es la red de seguridad de la base.

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b8c9d0e1f2a3"
down_revision: Union[str, None] = "e2d3c4f5a6b7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "uq_resena_activa_por_pedido",
        "resenas",
        ["id_usuario", "id_pedido"],
        unique=True,
        postgresql_where=sa.text("id_pedido IS NOT NULL AND activo"),
        sqlite_where=sa.text("id_pedido IS NOT NULL AND activo"),
    )


def downgrade() -> None:
    op.drop_index("uq_resena_activa_por_pedido", table_name="resenas")
