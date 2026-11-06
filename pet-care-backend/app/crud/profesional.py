from typing import Optional

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.profesional import Profesional
from app.models.usuario import Usuario
from app.models.veterinaria import Veterinaria
from app.schemas.profesional import CuentaProfesionalCreate, ProfesionalCreate, ProfesionalUpdate


def get_profesional_by_id(db: Session, id_profesional: int) -> Optional[Profesional]:
    """Busca un profesional por su ID."""
    return db.query(Profesional).filter(Profesional.id_profesional == id_profesional).first()


def get_profesionales_activos(db: Session) -> list[Profesional]:
    """Solo profesionales activos de veterinarias activas."""
    return (
        db.query(Profesional)
        .join(Veterinaria, Veterinaria.id_veterinaria == Profesional.id_veterinaria)
        .filter(Profesional.activo.is_(True), Veterinaria.activo.is_(True))
        .all()
    )


def get_profesionales_activos_by_veterinaria(db: Session, id_veterinaria: int) -> list[Profesional]:
    """Devuelve los profesionales activos de una veterinaria activa."""
    return (
        db.query(Profesional)
        .join(Veterinaria, Veterinaria.id_veterinaria == Profesional.id_veterinaria)
        .filter(
            Profesional.id_veterinaria == id_veterinaria,
            Profesional.activo.is_(True),
            Veterinaria.activo.is_(True),
        )
        .all()
    )


def create_profesional(db: Session, profesional_data: ProfesionalCreate) -> Profesional:
    """Crea un nuevo profesional."""
    nuevo_profesional = Profesional(**profesional_data.model_dump())
    db.add(nuevo_profesional)
    db.commit()
    db.refresh(nuevo_profesional)
    return nuevo_profesional


def update_profesional(
    db: Session, profesional: Profesional, profesional_data: ProfesionalUpdate
) -> Profesional:
    """Actualiza solo los campos recibidos en la petición."""
    datos = profesional_data.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(profesional, campo, valor)
    db.commit()
    db.refresh(profesional)
    return profesional


def desactivar_profesional(db: Session, profesional: Profesional) -> Profesional:
    """Soft delete: marca el profesional como inactivo sin borrar físicamente el registro.

    Si la ficha tiene cuenta, la desactiva tambien para que no quede un login
    de profesional apuntando a una ficha inactiva.
    """
    profesional.activo = False
    if profesional.id_usuario is not None:
        usuario = (
            db.query(Usuario).filter(Usuario.id_usuario == profesional.id_usuario).first()
        )
        if usuario is not None:
            usuario.activo = False
    db.commit()
    db.refresh(profesional)
    return profesional


def get_profesional_by_id_usuario(
    db: Session, id_usuario: int
) -> Optional[Profesional]:
    """Devuelve la ficha vinculada a una cuenta de profesional, si existe."""
    return (
        db.query(Profesional)
        .filter(Profesional.id_usuario == id_usuario)
        .first()
    )


def crear_cuenta_de_profesional(
    db: Session, profesional: Profesional, cuenta: CuentaProfesionalCreate
) -> Profesional:
    """Crea el usuario con rol 'profesional' y vincula la ficha en una transaccion."""
    usuario = Usuario(
        nombre_completo=profesional.nombre_completo,
        correo_electronico=cuenta.correo_electronico,
        contrasena_hash=hash_password(cuenta.contrasena),
        telefono=profesional.telefono,
    )
    usuario.rol = "profesional"
    db.add(usuario)
    db.flush()
    profesional.id_usuario = usuario.id_usuario
    db.commit()
    db.refresh(profesional)
    return profesional
