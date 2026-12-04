from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator

# La frecuencia no es texto libre: es una lista cerrada que el front
# muestra como select (misma lista que se valida aca).
FRECUENCIAS = ("unica", "diaria", "semanal", "mensual", "anual")


def _validar_texto_obligatorio(valor: str, longitud_maxima: int) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > longitud_maxima:
        raise ValueError(f"no puede superar los {longitud_maxima} caracteres")
    return valor


def _validar_texto_opcional(
    valor: Optional[str], longitud_maxima: Optional[int] = None
) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError(
            "no puede ser una cadena vacía o solo espacios; omite el campo en su lugar"
        )
    if longitud_maxima is not None and len(valor) > longitud_maxima:
        raise ValueError(f"no puede superar los {longitud_maxima} caracteres")
    return valor


def _normalizar_utc(valor: datetime) -> datetime:
    if valor.tzinfo is not None and valor.utcoffset() is not None:
        return valor.astimezone(timezone.utc)
    return valor.replace(tzinfo=timezone.utc)


def _validar_fecha_programada(valor: datetime) -> datetime:
    valor_utc = _normalizar_utc(valor)
    if valor_utc < datetime.now(timezone.utc):
        raise ValueError("no puede estar en el pasado")
    return valor_utc


def _validar_fecha_notificacion(valor: Optional[datetime]) -> Optional[datetime]:
    if valor is None:
        return None
    valor_utc = _normalizar_utc(valor)
    if valor_utc > datetime.now(timezone.utc):
        raise ValueError("no puede estar en el futuro")
    return valor_utc


def _validar_frecuencia_lista(valor: Optional[str]) -> Optional[str]:
    """Normaliza y valida contra la lista cerrada de frecuencias."""
    if valor is None:
        return None
    valor = valor.strip().lower()
    if not valor:
        raise ValueError(
            "no puede ser una cadena vacía o solo espacios; omite el campo en su lugar"
        )
    if valor not in FRECUENCIAS:
        raise ValueError(
            f"Frecuencia inválida. Valores permitidos: {', '.join(FRECUENCIAS)}"
        )
    return valor


class RecordatorioBase(BaseModel):
    """Campos compartidos entre creación y lectura."""

    id_mascota: int
    titulo: str
    descripcion: Optional[str] = None
    tipo: str
    fecha_programada: datetime
    frecuencia: Optional[str] = None
    notificado: bool = False
    fecha_notificacion: Optional[datetime] = None

    @field_validator("titulo")
    @classmethod
    def validar_titulo(cls, valor: str) -> str:
        return _validar_texto_obligatorio(valor, 100)

    @field_validator("tipo")
    @classmethod
    def validar_tipo(cls, valor: str) -> str:
        return _validar_texto_obligatorio(valor, 30).lower()

    @field_validator("descripcion")
    @classmethod
    def validar_descripcion(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor)

    @field_validator("frecuencia")
    @classmethod
    def validar_frecuencia(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_frecuencia_lista(valor)


class RecordatorioCreate(RecordatorioBase):
    """Lo que recibe el backend al crear un recordatorio."""

    @field_validator("fecha_programada")
    @classmethod
    def validar_fecha_programada(cls, valor: datetime) -> datetime:
        return _validar_fecha_programada(valor)

    @field_validator("fecha_notificacion")
    @classmethod
    def validar_fecha_notificacion(cls, valor: Optional[datetime]) -> Optional[datetime]:
        return _validar_fecha_notificacion(valor)


class RecordatorioUpdate(BaseModel):
    """Campos que se pueden actualizar en un recordatorio."""

    id_mascota: Optional[int] = None
    titulo: Optional[str] = None
    descripcion: Optional[str] = None
    tipo: Optional[str] = None
    fecha_programada: Optional[datetime] = None
    frecuencia: Optional[str] = None
    notificado: Optional[bool] = None
    fecha_notificacion: Optional[datetime] = None

    @field_validator("titulo")
    @classmethod
    def validar_titulo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_obligatorio(valor, 100) if valor is not None else valor

    @field_validator("tipo")
    @classmethod
    def validar_tipo(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_obligatorio(valor, 30).lower() if valor is not None else valor

    @field_validator("descripcion")
    @classmethod
    def validar_descripcion(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_texto_opcional(valor)

    @field_validator("frecuencia")
    @classmethod
    def validar_frecuencia(cls, valor: Optional[str]) -> Optional[str]:
        return _validar_frecuencia_lista(valor)

    @field_validator("fecha_programada")
    @classmethod
    def validar_fecha_programada(cls, valor: Optional[datetime]) -> Optional[datetime]:
        return _validar_fecha_programada(valor) if valor is not None else valor

    @field_validator("fecha_notificacion")
    @classmethod
    def validar_fecha_notificacion(cls, valor: Optional[datetime]) -> Optional[datetime]:
        return _validar_fecha_notificacion(valor)


class RecordatorioResponse(RecordatorioBase):
    """Lo que se devuelve al cliente."""

    model_config = ConfigDict(from_attributes=True)

    id_recordatorio: int
    activo: bool
    fecha_creacion: datetime


class RecordatorioCompletarResponse(BaseModel):
    """Resultado de completar un recordatorio y su siguiente ocurrencia si es recurrente."""

    recordatorio: RecordatorioResponse
    siguiente: Optional[RecordatorioResponse] = None
