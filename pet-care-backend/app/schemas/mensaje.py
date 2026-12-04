from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


def _validar_contenido(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    return valor


class MensajeBase(BaseModel):
    """Campos compartidos entre creación y lectura."""

    id_usuario_destinatario: int
    id_veterinaria: Optional[int] = None
    id_cita: Optional[int] = None
    contenido: str

    @field_validator("contenido")
    @classmethod
    def validar_contenido(cls, valor: str) -> str:
        return _validar_contenido(valor)


class MensajeCreate(MensajeBase):
    """Lo que recibe el backend al enviar un mensaje.

    Exige id_cita para acotar la mensajería a los participantes reales de una cita.
    """

    id_cita: int


class MensajeResponse(MensajeBase):
    """Lo que se devuelve al cliente."""

    model_config = ConfigDict(from_attributes=True)

    id_mensaje: int
    id_usuario_remitente: int
    leido: bool
    fecha_envio: datetime
