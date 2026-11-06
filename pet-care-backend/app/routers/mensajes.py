from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.crud.cita_veterinaria import get_cita_by_id
from app.crud.mascota import get_mascota_by_id
from app.crud.mensaje import (
    create_mensaje,
    get_conversacion,
    get_mensaje_by_id,
    get_mensajes_by_usuario,
    marcar_como_leido,
)
from app.crud.usuario import get_usuario_by_id
from app.crud.veterinaria import get_veterinaria_by_id
from app.database import get_db
from app.models.mensaje import Mensaje
from app.models.usuario import Usuario
from app.schemas.mensaje import MensajeCreate, MensajeResponse

router = APIRouter(prefix="/mensajes", tags=["Mensajes"])


def get_mensaje_del_usuario(db: Session, id_mensaje: int, id_usuario: int) -> Mensaje:
    """Devuelve un mensaje solo si el usuario autenticado es remitente o destinatario."""
    mensaje = get_mensaje_by_id(db, id_mensaje)
    if mensaje is None or id_usuario not in (
        mensaje.id_usuario_remitente,
        mensaje.id_usuario_destinatario,
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Mensaje no encontrado",
        )
    return mensaje


def validar_referencias_activas(
    db: Session,
    id_usuario_remitente: int,
    mensaje_data: MensajeCreate,
) -> None:
    """Valida que el destinatario, la veterinaria y la cita indicadas existan y sean consistentes."""
    if mensaje_data.id_usuario_destinatario == id_usuario_remitente:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes enviarte un mensaje a ti mismo",
        )

    destinatario = get_usuario_by_id(db, mensaje_data.id_usuario_destinatario)
    if destinatario is None or not destinatario.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El destinatario indicado no existe o no está activo",
        )

    if mensaje_data.id_veterinaria is not None:
        veterinaria = get_veterinaria_by_id(db, mensaje_data.id_veterinaria)
        if veterinaria is None or not veterinaria.activo:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La veterinaria indicada no existe o no está activa",
            )

    if mensaje_data.id_cita is not None:
        cita = get_cita_by_id(db, mensaje_data.id_cita)
        if cita is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La cita indicada no existe",
            )
        # Solo el cliente de la cita puede escribir en su hilo. El rol de
        # counterpart profesional llega cuando los profesionales tengan cuenta.
        mascota = get_mascota_by_id(db, cita.id_mascota)
        if mascota is None or mascota.id_usuario != id_usuario_remitente:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo los participantes de la cita pueden escribir en su hilo",
            )
        if (
            mensaje_data.id_veterinaria is not None
            and mensaje_data.id_veterinaria != cita.id_veterinaria
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La veterinaria indicada no corresponde a la cita",
            )


@router.post("", response_model=MensajeResponse, status_code=status.HTTP_201_CREATED)
def send_mensaje(
    mensaje_data: MensajeCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Envía un mensaje desde el usuario autenticado hacia otro usuario."""
    validar_referencias_activas(db, usuario_actual.id_usuario, mensaje_data)
    return create_mensaje(db, usuario_actual.id_usuario, mensaje_data)


@router.get("", response_model=list[MensajeResponse])
def list_my_mensajes(
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista todos los mensajes enviados o recibidos por el usuario autenticado."""
    return get_mensajes_by_usuario(db, usuario_actual.id_usuario)


@router.get("/conversacion/{id_otro_usuario}", response_model=list[MensajeResponse])
def get_mensajes_conversacion(
    id_otro_usuario: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Devuelve la conversación entre el usuario autenticado y otro usuario."""
    return get_conversacion(db, usuario_actual.id_usuario, id_otro_usuario)


@router.get("/{id_mensaje}", response_model=MensajeResponse)
def get_mensaje_detail(
    id_mensaje: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Obtiene el detalle de un mensaje del usuario autenticado."""
    return get_mensaje_del_usuario(db, id_mensaje, usuario_actual.id_usuario)


@router.patch("/{id_mensaje}/leido", response_model=MensajeResponse)
def mark_mensaje_as_read(
    id_mensaje: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Marca como leído un mensaje recibido por el usuario autenticado."""
    mensaje = get_mensaje_del_usuario(db, id_mensaje, usuario_actual.id_usuario)
    if mensaje.id_usuario_destinatario != usuario_actual.id_usuario:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el destinatario puede marcar el mensaje como leído",
        )
    return marcar_como_leido(db, mensaje)
