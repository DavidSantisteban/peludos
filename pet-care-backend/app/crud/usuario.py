from typing import Optional

from sqlalchemy.orm import Session

from app.models.gestor_veterinaria import GestorVeterinaria
from app.models.profesional import Profesional
from app.models.usuario import Usuario
from app.schemas.usuario import UsuarioCreate, UsuarioUpdate, UsuarioRolUpdate
from app.core.security import hash_password


def get_usuario_by_id(db: Session, id_usuario: int) -> Optional[Usuario]:
    """Busca un usuario por su ID."""
    return db.query(Usuario).filter(Usuario.id_usuario == id_usuario).first()


def get_usuario_by_correo(db: Session, correo_electronico: str) -> Optional[Usuario]:
    """Busca un usuario por su correo electrónico (usado en login y validación de duplicados)."""
    return (
        db.query(Usuario)
        .filter(Usuario.correo_electronico == correo_electronico)
        .first()
    )


def create_usuario(db: Session, usuario_data: UsuarioCreate) -> Usuario:
    """Crea un nuevo usuario, hasheando la contraseña antes de guardarla."""
    nuevo_usuario = Usuario(
        nombre_completo=usuario_data.nombre_completo,
        correo_electronico=usuario_data.correo_electronico,
        contrasena_hash=hash_password(usuario_data.contrasena),
        telefono=usuario_data.telefono,
        direccion=usuario_data.direccion,
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return nuevo_usuario

def update_usuario(
    db: Session, usuario: Usuario, usuario_data: UsuarioUpdate
) -> Usuario:
    """Actualiza solo los campos que vienen con valor (actualización parcial)."""
    datos = usuario_data.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(usuario, campo, valor)
    db.commit()
    db.refresh(usuario)
    return usuario


def get_usuarios(
    db: Session,
    skip: int = 0,
    limit: int = 50,
    rol: Optional[str] = None,
    activo: Optional[bool] = None,
) -> list[Usuario]:
    """Lista de usuarios para el panel de administracion, paginada.

    Sin filtros devuelve activos e inactivos: el admin necesita ver ambos
    para poder reactivar cuentas desactivadas.
    """
    query = db.query(Usuario)
    if rol is not None:
        query = query.filter(Usuario.rol == rol)
    if activo is not None:
        query = query.filter(Usuario.activo.is_(activo))
    return query.order_by(Usuario.id_usuario).offset(skip).limit(limit).all()


def contar_usuarios_activos_con_rol(db: Session, rol: str) -> int:
    """Cuantos usuarios activos hay con un rol dado (guardia de 'ultimo admin')."""
    return (
        db.query(Usuario)
        .filter(Usuario.rol == rol, Usuario.activo.is_(True))
        .count()
    )


def tiene_ficha_laboral_activa(db: Session, id_usuario: int) -> bool:
    """True si el usuario tiene ficha activa de profesional o gestor."""
    prof = (
        db.query(Profesional)
        .filter(
            Profesional.id_usuario == id_usuario,
            Profesional.activo.is_(True),
        )
        .first()
    )
    if prof is not None:
        return True
    gestor = (
        db.query(GestorVeterinaria)
        .filter(
            GestorVeterinaria.id_usuario == id_usuario,
            GestorVeterinaria.activo.is_(True),
        )
        .first()
    )
    return gestor is not None


def _sincronizar_fichas_laborales(
    db: Session, id_usuario: int, activo: bool
) -> None:
    prof = (
        db.query(Profesional)
        .filter(Profesional.id_usuario == id_usuario)
        .first()
    )
    if prof is not None:
        prof.activo = activo
    gestor = (
        db.query(GestorVeterinaria)
        .filter(GestorVeterinaria.id_usuario == id_usuario)
        .first()
    )
    if gestor is not None:
        gestor.activo = activo


def desactivar_usuario(db: Session, usuario: Usuario) -> Usuario:
    """Soft delete: marca el usuario como inactivo y sincroniza su ficha laboral."""
    usuario.activo = False
    _sincronizar_fichas_laborales(db, usuario.id_usuario, False)
    db.commit()
    db.refresh(usuario)
    return usuario


def cambiar_activo_usuario(db: Session, usuario: Usuario, activo: bool) -> Usuario:
    """Activa o desactiva la cuenta y sincroniza su ficha de profesional o gestor."""
    cambio = activo != usuario.activo
    usuario.activo = activo
    if cambio:
        _sincronizar_fichas_laborales(db, usuario.id_usuario, activo)
    db.commit()
    db.refresh(usuario)
    return usuario


def actualizar_rol_usuario(
    db: Session, usuario: Usuario, rol_data: UsuarioRolUpdate
) -> Usuario:
    """Cambia el rol de un usuario. Solo debe invocarse desde un endpoint
    protegido con require_roles("administrador")."""
    usuario.rol = rol_data.rol
    db.commit()
    db.refresh(usuario)
    return usuario