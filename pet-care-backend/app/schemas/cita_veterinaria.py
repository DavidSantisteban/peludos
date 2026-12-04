from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


ESTADOS_CITA = ("programada", "confirmada", "completada", "cancelada")


def _validar_motivo(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > 200:
        raise ValueError("no puede superar los 200 caracteres")
    return valor


def _validar_estado(valor: str) -> str:
    valor = valor.strip().lower()
    if valor not in ESTADOS_CITA:
        raise ValueError(
            "el estado solo puede ser 'programada', 'confirmada', "
            "'completada' o 'cancelada'"
        )
    return valor


def _validar_notas(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede ser una cadena vacía o solo espacios; omite el campo en su lugar")
    return valor


def _normalizar_utc(valor: datetime) -> datetime:
    if valor.tzinfo is not None and valor.utcoffset() is not None:
        return valor.astimezone(timezone.utc)
    return valor.replace(tzinfo=timezone.utc)


def _validar_fecha_cita(valor: datetime) -> datetime:
    valor_utc = _normalizar_utc(valor)
    if valor_utc < datetime.now(timezone.utc):
        raise ValueError("no puede estar en el pasado")
    return valor_utc


class CitaVeterinariaBase(BaseModel):
    """Campos compartidos entre creación y lectura."""

    id_mascota: int
    id_profesional: int
    id_veterinaria: int
    fecha_cita: datetime
    motivo: str
    notas: Optional[str] = None

    @field_validator("motivo")
    @classmethod
    def validar_motivo(cls, valor: str) -> str:
        return _validar_motivo(valor)

    @field_validator("notas")
    @classmethod
    def validar_notas(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_notas(valor)


class CitaVeterinariaCreate(CitaVeterinariaBase):
    """Lo que recibe el backend al crear una cita.

    No acepta 'estado': toda cita nueva nace en 'programada'.
    """

    model_config = ConfigDict(extra="forbid")

    @field_validator("fecha_cita")
    @classmethod
    def validar_fecha_cita(cls, valor: datetime) -> datetime:
        return _validar_fecha_cita(valor)


class CitaVeterinariaUpdate(BaseModel):
    """Campos que se pueden actualizar en una cita."""

    id_mascota: Optional[int] = None
    id_profesional: Optional[int] = None
    id_veterinaria: Optional[int] = None
    fecha_cita: Optional[datetime] = None
    motivo: Optional[str] = None
    estado: Optional[str] = None
    notas: Optional[str] = None

    @field_validator("motivo")
    @classmethod
    def validar_motivo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_motivo(valor) if valor is not None else valor

    @field_validator("estado")
    @classmethod
    def validar_estado(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_estado(valor) if valor is not None else valor

    @field_validator("notas")
    @classmethod
    def validar_notas(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_notas(valor)

    @field_validator("fecha_cita")
    @classmethod
    def validar_fecha_cita(cls, valor: Optional[datetime]) -> Optional[datetime]:
        return _validar_fecha_cita(valor) if valor is not None else valor


class CitaEstadoUpdate(BaseModel):
    """Lo que se recibe para cambiar el estado de una cita.

    El profesional asignado lo usa para confirmar, completar o cancelar;
    el admin puede escribir cualquier estado valido.
    """

    estado: str

    @field_validator("estado")
    @classmethod
    def validar_estado(cls, valor: str) -> str:
        return _validar_estado(valor)


class CitaContactoResponse(BaseModel):
    """IDs necesarios para abrir una conversacion de una cita.

    Con la contraparte resuelta en el backend, la UI no tiene que adivinar
    a quien enviar el mensaje.
    """

    id_cita: int
    id_usuario_cliente: int
    id_usuario_profesional: Optional[int] = None
    id_profesional: int
    id_veterinaria: int


class CitaVeterinariaResponse(CitaVeterinariaBase):
    """Lo que se devuelve al cliente."""

    model_config = ConfigDict(from_attributes=True)

    id_cita: int
    estado: str
    fecha_creacion: datetime
    # nombre de la mascota, resuelto por el backend (column_property):
    # profesional y admin no pueden leer fichas ajenas para resolverlo.
    mascota_nombre: Optional[str] = None
