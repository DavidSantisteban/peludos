from typing import Optional

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.gestor_veterinaria import GestorVeterinaria
from app.models.usuario import Usuario
from app.models.veterinaria import Veterinaria
from app.schemas.gestor_veterinaria import (
    CuentaGestorCreate,
    GestorVeterinariaCreate,
    GestorVeterinariaUpdate,
)


def get_gestor_by_id(db: Session, id_gestor: int) -> Optional[GestorVeterinaria]:
    """Busca un gestor por su ID."""
    return db.query(GestorVeterinaria).filter(GestorVeterinaria.id_gestor == id_gestor).first()


def get_gestores_activos(db: Session) -> list[GestorVeterinaria]:
    """Solo gestores activos de veterinarias activas."""
    return (
        db.query(GestorVeterinaria)
        .join(Veterinaria, Veterinaria.id_veterinaria == GestorVeterinaria.id_veterinaria)
        .filter(GestorVeterinaria.activo.is_(True), Veterinaria.activo.is_(True))
        .all()
    )


def get_gestores_activos_by_veterinaria(db: Session, id_veterinaria: int) -> list[GestorVeterinaria]:
    """Devuelve los gestores activos de una veterinaria activa."""
    return (
        db.query(GestorVeterinaria)
        .join(Veterinaria, Veterinaria.id_veterinaria == GestorVeterinaria.id_veterinaria)
        .filter(
            GestorVeterinaria.id_veterinaria == id_veterinaria,
            GestorVeterinaria.activo.is_(True),
            Veterinaria.activo.is_(True),
        )
        .all()
    )


def create_gestor(db: Session, gestor_data: GestorVeterinariaCreate) -> GestorVeterinaria:
    """Crea una nueva ficha de gestor."""
    nuevo_gestor = GestorVeterinaria(**gestor_data.model_dump())
    db.add(nuevo_gestor)
    db.commit()
    db.refresh(nuevo_gestor)
    return nuevo_gestor


def update_gestor(
    db: Session, gestor: GestorVeterinaria, gestor_data: GestorVeterinariaUpdate
) -> GestorVeterinaria:
    """Actualiza solo los campos recibidos en la peticion."""
    datos = gestor_data.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(gestor, campo, valor)
    db.commit()
    db.refresh(gestor)
    return gestor


def desactivar_gestor(db: Session, gestor: GestorVeterinaria) -> GestorVeterinaria:
    """Soft delete: marca el gestor como inactivo sin borrar fisicamente el registro.

    Si la ficha tiene cuenta, la desactiva tambien para que no quede un login
    de gestor apuntando a una ficha inactiva.
    """
    gestor.activo = False
    if gestor.id_usuario is not None:
        usuario = (
            db.query(Usuario).filter(Usuario.id_usuario == gestor.id_usuario).first()
        )
        if usuario is not None:
            usuario.activo = False
    db.commit()
    db.refresh(gestor)
    return gestor


def get_gestor_by_id_usuario(db: Session, id_usuario: int) -> Optional[GestorVeterinaria]:
    """Devuelve la ficha vinculada a una cuenta de gestor, si existe."""
    return (
        db.query(GestorVeterinaria)
        .filter(GestorVeterinaria.id_usuario == id_usuario)
        .first()
    )


def crear_cuenta_de_gestor(
    db: Session, gestor: GestorVeterinaria, cuenta: CuentaGestorCreate
) -> GestorVeterinaria:
    """Crea el usuario con rol 'gestor' y vincula la ficha en una transaccion."""
    usuario = Usuario(
        nombre_completo=gestor.nombre_completo,
        correo_electronico=cuenta.correo_electronico,
        contrasena_hash=hash_password(cuenta.contrasena),
        telefono=gestor.telefono,
    )
    usuario.rol = "gestor"
    db.add(usuario)
    db.flush()
    gestor.id_usuario = usuario.id_usuario
    db.commit()
    db.refresh(gestor)
    return gestor
