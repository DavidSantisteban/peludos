from typing import Optional

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.models.mensaje import Mensaje
from app.schemas.mensaje import MensajeCreate


def get_mensaje_by_id(db: Session, id_mensaje: int) -> Optional[Mensaje]:
    """Busca un mensaje por su ID."""
    return db.query(Mensaje).filter(Mensaje.id_mensaje == id_mensaje).first()


def get_mensajes_by_usuario(db: Session, id_usuario: int) -> list[Mensaje]:
    """Devuelve todos los mensajes donde el usuario es remitente o destinatario."""
    return (
        db.query(Mensaje)
        .filter(
            or_(
                Mensaje.id_usuario_remitente == id_usuario,
                Mensaje.id_usuario_destinatario == id_usuario,
            )
        )
        .order_by(Mensaje.fecha_envio.desc())
        .all()
    )


def get_conversacion(
    db: Session, id_usuario: int, id_otro_usuario: int
) -> list[Mensaje]:
    """Devuelve los mensajes intercambiados entre dos usuarios, en orden cronológico."""
    return (
        db.query(Mensaje)
        .filter(
            or_(
                and_(
                    Mensaje.id_usuario_remitente == id_usuario,
                    Mensaje.id_usuario_destinatario == id_otro_usuario,
                ),
                and_(
                    Mensaje.id_usuario_remitente == id_otro_usuario,
                    Mensaje.id_usuario_destinatario == id_usuario,
                ),
            )
        )
        .order_by(Mensaje.fecha_envio)
        .all()
    )


def create_mensaje(
    db: Session, id_usuario_remitente: int, mensaje_data: MensajeCreate
) -> Mensaje:
    """Crea un nuevo mensaje enviado por el usuario autenticado."""
    nuevo_mensaje = Mensaje(
        id_usuario_remitente=id_usuario_remitente,
        **mensaje_data.model_dump(),
    )
    db.add(nuevo_mensaje)
    db.commit()
    db.refresh(nuevo_mensaje)
    return nuevo_mensaje


def marcar_como_leido(db: Session, mensaje: Mensaje) -> Mensaje:
    """Marca un mensaje como leído."""
    mensaje.leido = True
    db.commit()
    db.refresh(mensaje)
    return mensaje
