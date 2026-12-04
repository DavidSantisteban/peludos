from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.usuario import Usuario
from app.schemas.usuario import (
    ROLES_VALIDOS,
    UsuarioActivoUpdate,
    UsuarioResponse,
    UsuarioUpdate,
    UsuarioRolUpdate,
)
from app.crud.usuario import (
    update_usuario,
    desactivar_usuario,
    actualizar_rol_usuario,
    cambiar_activo_usuario,
    contar_usuarios_activos_con_rol,
    get_usuario_by_id,
    get_usuarios,
    tiene_ficha_laboral_activa,
)
from app.core.security import get_current_user, require_roles

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


@router.get("/me", response_model=UsuarioResponse)
def read_current_user(usuario_actual: Usuario = Depends(get_current_user)):
    """Devuelve la información del usuario autenticado (dueño del token)."""
    return usuario_actual

@router.patch("/me", response_model=UsuarioResponse)
def update_current_user(
    usuario_data: UsuarioUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Actualiza los datos del usuario autenticado (actualización parcial)."""
    return update_usuario(db, usuario_actual, usuario_data)


@router.delete("/me", response_model=UsuarioResponse)
def deactivate_current_user(
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Desactiva (soft delete) al usuario autenticado. No borra el registro físicamente."""
    if (
        usuario_actual.rol == "administrador"
        and contar_usuarios_activos_con_rol(db, "administrador") <= 1
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede desactivar al último administrador activo",
        )
    return desactivar_usuario(db, usuario_actual)


@router.get("", response_model=list[UsuarioResponse])
def list_usuarios(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    rol: Optional[str] = Query(None),
    activo: Optional[bool] = Query(None),
    _administrador: Usuario = Depends(require_roles("administrador")),
    db: Session = Depends(get_db),
):
    """Lista paginada de usuarios. Solo administradores.

    Incluye inactivos por defecto: el panel necesita verlos para reactivar.
    """
    del _administrador
    if rol is not None and rol not in ROLES_VALIDOS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Rol invalido. Los roles validos son: {', '.join(ROLES_VALIDOS)}",
        )
    return get_usuarios(db, skip=skip, limit=limit, rol=rol, activo=activo)


@router.patch("/{id_usuario}/activo", response_model=UsuarioResponse)
def update_usuario_activo(
    id_usuario: int,
    estado_data: UsuarioActivoUpdate,
    usuario_actual: Usuario = Depends(require_roles("administrador")),
    db: Session = Depends(get_db),
):
    """Activa o desactiva la cuenta de un usuario. Solo administradores.

    Reglas:
    - Nadie se desactiva a si mismo (cerraria su propia sesion de admin).
    - No se desactiva al ultimo administrador activo.
    - La ficha de profesional vinculada se desactiva/reactiva en bloque, para
      no dejar cuentas de login habilitadas con ficha inactiva (o viceversa).
    """
    usuario = get_usuario_by_id(db, id_usuario)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )

    if (
        not estado_data.activo
        and usuario.id_usuario == usuario_actual.id_usuario
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes desactivar tu propia cuenta",
        )

    # Nota: la guardia de 'ultimo administrador' vive en PATCH /{id}/rol,
    # porque aqui el llamador siempre es un admin activo y la
    # auto-desactivacion ya esta bloqueada.

    return cambiar_activo_usuario(db, usuario, estado_data.activo)


@router.patch("/{id_usuario}/rol", response_model=UsuarioResponse)
def update_user_role(
    id_usuario: int,
    rol_data: UsuarioRolUpdate,
    _administrador: Usuario = Depends(require_roles("administrador")),
    db: Session = Depends(get_db),
):
    """Cambia el rol de un usuario. Restringido únicamente a administradores.

    Permite promover un usuario a `administrador` o devolverlo a `cliente`.
    """
    usuario = get_usuario_by_id(db, id_usuario)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )
    if tiene_ficha_laboral_activa(db, usuario.id_usuario):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede cambiar el rol manualmente mientras exista una ficha laboral activa",
        )
    if (
        usuario.activo
        and rol_data.rol != "administrador"
        and contar_usuarios_activos_con_rol(db, "administrador") <= 1
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede quitar el rol al último administrador activo",
        )
    return actualizar_rol_usuario(db, usuario, rol_data)