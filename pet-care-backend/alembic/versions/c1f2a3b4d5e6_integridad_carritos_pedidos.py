"""integridad de carritos y pedidos

Revision ID: c1f2a3b4d5e6
Revises: a7b8c9d0e1f2
Create Date: 2026-11-06 16:30:00.000000

Aplica dos reglas de integridad que antes solo vivian en el codigo:

1. detalle_carrito: un producto ocupa a lo sumo una linea por carrito.
   Antes de crear el constraint se fusionan las lineas duplicadas sumando
   cantidades. El stock quedo sin validar en esa fusion: los carritos ya
   comprados son historial y cualquier pedido nuevo revalida stock.
2. carrito_compras: un usuario solo puede tener un carrito activo.
   Indice parcial (estado = 'activo'), porque los comprados y abandonados
   son historial y si son varios por usuario.

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c1f2a3b4d5e6"
down_revision: Union[str, None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    dialecto = op.get_bind().dialect.name

    # 1. Fusionar lineas duplicadas: primero actualizar la primera fila con la
    # suma de cantidades y subtotal recalculado, y recien despues borrar los duplicados.
    op.execute(
        """
        UPDATE detalle_carrito
        SET cantidad = (
                SELECT total.cantidad_total
                FROM (
                    SELECT id_carrito, id_producto, sum(cantidad) AS cantidad_total
                    FROM detalle_carrito
                    GROUP BY id_carrito, id_producto
                ) AS total
                WHERE total.id_carrito = detalle_carrito.id_carrito
                  AND total.id_producto = detalle_carrito.id_producto
            ),
            subtotal = precio_unitario * (
                SELECT total.cantidad_total
                FROM (
                    SELECT id_carrito, id_producto, sum(cantidad) AS cantidad_total
                    FROM detalle_carrito
                    GROUP BY id_carrito, id_producto
                ) AS total
                WHERE total.id_carrito = detalle_carrito.id_carrito
                  AND total.id_producto = detalle_carrito.id_producto
            )
        WHERE id_detalle_carrito IN (
            SELECT min(id_detalle_carrito)
            FROM detalle_carrito
            GROUP BY id_carrito, id_producto
        )
        """
    )
    op.execute(
        """
        DELETE FROM detalle_carrito
        WHERE id_detalle_carrito NOT IN (
            SELECT min(id_detalle_carrito)
            FROM detalle_carrito
            GROUP BY id_carrito, id_producto
        )
        """
    )

    if dialecto == "postgresql":
        op.create_unique_constraint(
            "uq_detalle_carrito_carrito_producto",
            "detalle_carrito",
            ["id_carrito", "id_producto"],
        )
    else:
        with op.batch_alter_table("detalle_carrito") as batch:
            batch.create_unique_constraint(
                "uq_detalle_carrito_carrito_producto",
                ["id_carrito", "id_producto"],
            )

    # 2. Un carrito activo por usuario: si existen duplicados previos, se conserva
    # el mas reciente (max id_carrito) y los anteriores pasan a 'abandonado'.
    op.execute(
        """
        UPDATE carrito_compras
        SET estado = 'abandonado'
        WHERE estado = 'activo'
          AND id_carrito NOT IN (
              SELECT max(id_carrito)
              FROM carrito_compras
              WHERE estado = 'activo'
              GROUP BY id_usuario
          )
        """
    )
    if dialecto == "postgresql":
        op.create_index(
            "uq_carrito_activo_por_usuario",
            "carrito_compras",
            ["id_usuario"],
            unique=True,
            postgresql_where=sa.text("estado = 'activo'"),
        )
    else:
        op.create_index(
            "uq_carrito_activo_por_usuario",
            "carrito_compras",
            ["id_usuario"],
            unique=True,
            sqlite_where=sa.text("estado = 'activo'"),
        )


def downgrade() -> None:
    dialecto = op.get_bind().dialect.name
    op.drop_index("uq_carrito_activo_por_usuario", table_name="carrito_compras")
    if dialecto == "postgresql":
        op.drop_constraint(
            "uq_detalle_carrito_carrito_producto",
            "detalle_carrito",
            type_="unique",
        )
    else:
        with op.batch_alter_table("detalle_carrito") as batch:
            batch.drop_constraint("uq_detalle_carrito_carrito_producto")
