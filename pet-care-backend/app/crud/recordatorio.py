import calendar
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.mascota import Mascota
from app.models.recordatorio import Recordatorio
from app.schemas.recordatorio import RecordatorioCreate, RecordatorioUpdate

FRECUENCIAS_RECURRENTES = ("diaria", "semanal", "mensual", "anual")


def _como_utc(fecha: datetime) -> datetime:
    if fecha.tzinfo is not None and fecha.utcoffset() is not None:
        return fecha.astimezone(timezone.utc)
    return fecha.replace(tzinfo=timezone.utc)


def calcular_proxima_fecha(fecha_base: datetime, frecuencia: str) -> datetime:
    """Calcula la próxima fecha según frecuencia usando stdlib (fin de mes y bisiestos)."""
    base = _como_utc(fecha_base)
    if frecuencia == "diaria":
        return base + timedelta(days=1)
    if frecuencia == "semanal":
        return base + timedelta(days=7)
    if frecuencia == "mensual":
        anio = base.year + (1 if base.month == 12 else 0)
        mes = 1 if base.month == 12 else base.month + 1
        dia = min(base.day, calendar.monthrange(anio, mes)[1])
        return base.replace(year=anio, month=mes, day=dia)
    if frecuencia == "anual":
        anio = base.year + 1
        dia = min(base.day, calendar.monthrange(anio, base.month)[1])
        return base.replace(year=anio, day=dia)
    raise ValueError(f"Frecuencia no recurrente: {frecuencia}")


def get_recordatorio_by_id(
    db: Session, id_recordatorio: int
) -> Optional[Recordatorio]:
    """Busca un recordatorio por su ID."""
    return (
        db.query(Recordatorio)
        .filter(Recordatorio.id_recordatorio == id_recordatorio)
        .first()
    )


def get_recordatorios_activos_by_usuario(
    db: Session, id_usuario: int, id_mascota: Optional[int] = None
) -> list[Recordatorio]:
    """Devuelve los recordatorios activos de las mascotas del usuario autenticado."""
    query = (
        db.query(Recordatorio)
        .join(Mascota, Mascota.id_mascota == Recordatorio.id_mascota)
        .filter(
            Mascota.id_usuario == id_usuario,
            Mascota.activo.is_(True),
            Recordatorio.activo.is_(True),
        )
    )
    if id_mascota is not None:
        query = query.filter(Recordatorio.id_mascota == id_mascota)
    return query.order_by(Recordatorio.fecha_programada).all()


def create_recordatorio(
    db: Session, recordatorio_data: RecordatorioCreate
) -> Recordatorio:
    """Crea un nuevo recordatorio."""
    nuevo_recordatorio = Recordatorio(**recordatorio_data.model_dump())
    db.add(nuevo_recordatorio)
    db.commit()
    db.refresh(nuevo_recordatorio)
    return nuevo_recordatorio


def update_recordatorio(
    db: Session, recordatorio: Recordatorio, recordatorio_data: RecordatorioUpdate
) -> Recordatorio:
    """Actualiza solo los campos recibidos en la petición."""
    datos = recordatorio_data.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(recordatorio, campo, valor)
    db.commit()
    db.refresh(recordatorio)
    return recordatorio


def desactivar_recordatorio(
    db: Session, recordatorio: Recordatorio
) -> Recordatorio:
    """Soft delete: marca el recordatorio como inactivo sin borrarlo físicamente."""
    recordatorio.activo = False
    db.commit()
    db.refresh(recordatorio)
    return recordatorio


def completar_recordatorio(
    db: Session, id_recordatorio: int
) -> tuple[Recordatorio, Optional[Recordatorio]]:
    """Marca un recordatorio como notificado y crea la siguiente ocurrencia si es recurrente."""
    rec = (
        db.query(Recordatorio)
        .filter(Recordatorio.id_recordatorio == id_recordatorio)
        .with_for_update()
        .first()
    )
    if rec is None or not rec.activo:
        raise LookupError("Recordatorio no encontrado")
    if rec.notificado:
        raise ValueError("El recordatorio ya fue completado")

    ahora = datetime.now(timezone.utc)
    rec.notificado = True
    rec.fecha_notificacion = ahora

    siguiente: Optional[Recordatorio] = None
    if rec.frecuencia in FRECUENCIAS_RECURRENTES:
        base = max(_como_utc(rec.fecha_programada), ahora)
        siguiente = Recordatorio(
            id_mascota=rec.id_mascota,
            titulo=rec.titulo,
            descripcion=rec.descripcion,
            tipo=rec.tipo,
            fecha_programada=calcular_proxima_fecha(base, rec.frecuencia),
            frecuencia=rec.frecuencia,
            notificado=False,
        )
        db.add(siguiente)

    db.commit()
    db.refresh(rec)
    if siguiente is not None:
        db.refresh(siguiente)
    return rec, siguiente
