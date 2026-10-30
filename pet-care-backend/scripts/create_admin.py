"""Script de bootstrap para crear o promover el primer usuario administrador.

Uso (dentro del contenedor de la API):

    docker compose run --rm -e PYTHONPATH=/app api \\
        python scripts/create_admin.py --correo admin@peludos.com --nombre "Admin" --contrasena "cambia-esto"

Si el correo ya existe, el usuario se promueve a rol "administrador"
(no se le cambia la contraseña). Si no existe, se crea desde cero ya
con rol "administrador".

Este script existe porque no hay ningún endpoint HTTP que permita crear
el primer administrador del sistema (todo registro público via
POST /auth/register siempre cae en rol "cliente", y el único endpoint
que cambia roles, PATCH /usuarios/{id}/rol, requiere ya ser administrador).
"""

import argparse
import sys

from app.database import SessionLocal
from app.crud.usuario import get_usuario_by_correo, create_usuario
from app.schemas.usuario import UsuarioCreate


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Crea o promueve un usuario a rol administrador."
    )
    parser.add_argument("--correo", required=True, help="Correo electrónico del admin")
    parser.add_argument(
        "--nombre",
        default="Administrador",
        help="Nombre completo (solo se usa si el usuario no existe todavía)",
    )
    parser.add_argument(
        "--contrasena",
        required=False,
        help="Contraseña en texto plano (obligatoria solo si el usuario no existe todavía)",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        usuario = get_usuario_by_correo(db, args.correo)

        if usuario is not None:
            if usuario.rol == "administrador":
                print(f"El usuario '{args.correo}' ya es administrador. Nada que hacer.")
                return
            usuario.rol = "administrador"
            db.commit()
            print(f"Usuario '{args.correo}' promovido a administrador.")
            return

        if not args.contrasena:
            print(
                "El usuario no existe todavía. Debes indicar --contrasena para crearlo.",
                file=sys.stderr,
            )
            sys.exit(1)

        nuevo_usuario = create_usuario(
            db,
            UsuarioCreate(
                nombre_completo=args.nombre,
                correo_electronico=args.correo,
                contrasena=args.contrasena,
            ),
        )
        nuevo_usuario.rol = "administrador"
        db.commit()
        print(f"Usuario administrador '{args.correo}' creado correctamente.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
