from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.crud.cita_veterinaria import (
    cancelar_cita,
    create_cita,
    get_cita_by_id,
    get_citas_by_usuario,
    get_citas_by_profesional,
    get_citas_by_veterinaria,
    update_cita,
)
from app.crud.gestor_veterinaria import get_gestor_by_id_usuario
from app.crud.mascota import get_mascota_by_id
from app.crud.profesional import get_profesional_by_id, get_profesional_by_id_usuario
from app.crud.veterinaria import get_veterinaria_by_id
from app.database import get_db
from app.models.cita_veterinaria import CitaVeterinaria
from app.models.usuario import Usuario
from app.schemas.cita_veterinaria import (
    CitaContactoResponse,
    CitaEstadoUpdate,
    CitaVeterinariaCreate,
    CitaVeterinariaResponse,
    CitaVeterinariaUpdate,
)

router = APIRouter(prefix="/citas-veterinarias", tags=["Citas veterinarias"])

ESTADOS_ACTIVOS_CITA = ("programada", "confirmada")
ESTADOS_TERMINALES_CITA = {"completada", "cancelada"}
VENTANA_CITA_MINUTOS = 30
TRANSICIONES_CITA = {
    "programada": {"confirmada", "cancelada"},
    "confirmada": {"completada", "cancelada"},
    "completada": set(),
    "cancelada": set(),
}


def _como_utc(fecha: datetime) -> datetime:
    if fecha.tzinfo is not None and fecha.utcoffset() is not None:
        return fecha.astimezone(timezone.utc)
    return fecha.replace(tzinfo=timezone.utc)


def validar_disponibilidad_profesional(
    db: Session,
    id_profesional: int,
    fecha_cita: datetime,
    excluir_id_cita: int | None = None,
) -> None:
    """Impide doble reserva del mismo profesional dentro de la ventana de turno."""
    objetivo = _como_utc(fecha_cita)
    consulta = db.query(CitaVeterinaria).filter(
        CitaVeterinaria.id_profesional == id_profesional,
        CitaVeterinaria.estado.in_(ESTADOS_ACTIVOS_CITA),
    )
    if excluir_id_cita is not None:
        consulta = consulta.filter(CitaVeterinaria.id_cita != excluir_id_cita)
    for existente in consulta.all():
        diferencia = abs((_como_utc(existente.fecha_cita) - objetivo).total_seconds())
        if diferencia < VENTANA_CITA_MINUTOS * 60:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"El profesional ya tiene una cita programada en ese horario "
                    f"(ventana mínima de {VENTANA_CITA_MINUTOS} minutos)"
                ),
            )


def get_cita_del_usuario(db: Session, id_cita: int, id_usuario: int) -> CitaVeterinaria:
    """Devuelve una cita solo si pertenece a una mascota del usuario autenticado."""
    cita = get_cita_by_id(db, id_cita)
    if cita is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    mascota = get_mascota_by_id(db, cita.id_mascota)
    if (
        mascota is None
        or mascota.id_usuario != id_usuario
        or not mascota.activo
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    return cita


def get_cita_del_profesional(
    db: Session, id_cita: int, id_usuario_profesional: int
) -> CitaVeterinaria:
    """Devuelve una cita solo si el profesional asignado es el usuario autenticado."""
    cita = get_cita_by_id(db, id_cita)
    if cita is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    profesional = get_profesional_by_id(db, cita.id_profesional)
    veterinaria = (
        get_veterinaria_by_id(db, profesional.id_veterinaria)
        if profesional is not None
        else None
    )
    if (
        profesional is None
        or not profesional.activo
        or veterinaria is None
        or not veterinaria.activo
        or profesional.id_usuario != id_usuario_profesional
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    return cita


def get_gestor_del_consultorio(
    db: Session, usuario_actual: Usuario, cita: CitaVeterinaria
) -> None:
    """Guard: el gestor autenticado debe tener ficha y gestionar la
    veterinaria de la cita. Si no, la cita 'no existe' para el."""
    ficha = get_gestor_by_id_usuario(db, usuario_actual.id_usuario)
    veterinaria = (
        get_veterinaria_by_id(db, ficha.id_veterinaria)
        if ficha is not None
        else None
    )
    if (
        ficha is None
        or not ficha.activo
        or veterinaria is None
        or not veterinaria.activo
        or ficha.id_veterinaria != cita.id_veterinaria
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )


def validar_reasignacion_de_profesional(db: Session, cita: CitaVeterinaria, id_nuevo_profesional: int) -> None:
    """El gestor reasigna la cita a un profesional activo de la MISMA veterinaria."""
    profesional = get_profesional_by_id(db, id_nuevo_profesional)
    if (
        profesional is None
        or not profesional.activo
        or profesional.id_veterinaria != cita.id_veterinaria
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El profesional indicado no existe, no está activo o no pertenece a esta veterinaria",
        )


def participantes_de_cita(db: Session, cita: CitaVeterinaria) -> tuple[int, int | None]:
    """IDs de usuario (cliente, profesional). El profesional puede no tener cuenta."""
    mascota = get_mascota_by_id(db, cita.id_mascota)
    profesional = get_profesional_by_id(db, cita.id_profesional)
    cliente = mascota.id_usuario if mascota and mascota.activo else None
    profesional_usuario = (
        profesional.id_usuario
        if profesional is not None and profesional.activo
        else None
    )
    return (cliente, profesional_usuario)


def validar_referencias_activas(
    db: Session, id_usuario: int, id_mascota: int, id_profesional: int, id_veterinaria: int
) -> None:
    """Valida pertenencia de la mascota y consistencia de la atención."""
    mascota = get_mascota_by_id(db, id_mascota)
    if mascota is None or mascota.id_usuario != id_usuario or not mascota.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La mascota indicada no existe, no te pertenece o no está activa",
        )

    profesional = get_profesional_by_id(db, id_profesional)
    veterinaria = get_veterinaria_by_id(db, id_veterinaria)
    if (
        profesional is None
        or not profesional.activo
        or veterinaria is None
        or not veterinaria.activo
        or profesional.id_veterinaria != id_veterinaria
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El profesional o la veterinaria indicada no existe, no está activa o no corresponden",
        )


@router.post("", response_model=CitaVeterinariaResponse, status_code=status.HTTP_201_CREATED)
def create_cita_for_current_user(
    cita_data: CitaVeterinariaCreate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea una cita para una mascota del usuario autenticado."""
    validar_referencias_activas(
        db,
        usuario_actual.id_usuario,
        cita_data.id_mascota,
        cita_data.id_profesional,
        cita_data.id_veterinaria,
    )
    validar_disponibilidad_profesional(
        db, cita_data.id_profesional, cita_data.fecha_cita
    )
    try:
        return create_cita(db, cita_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El profesional ya tiene una cita programada en ese horario",
        )


@router.get("", response_model=list[CitaVeterinariaResponse])
def list_my_citas(
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista las citas de las mascotas del usuario autenticado."""
    return get_citas_by_usuario(db, usuario_actual.id_usuario)


@router.get("/mias", response_model=list[CitaVeterinariaResponse])
def list_my_citas_profesional(
    usuario_actual: Usuario = Depends(require_roles("profesional")),
    db: Session = Depends(get_db),
):
    """Citas asignadas al profesional autenticado."""
    return get_citas_by_profesional(db, usuario_actual.id_usuario)


@router.get("/mias/{id_cita}", response_model=CitaVeterinariaResponse)
def get_my_cita_profesional(
    id_cita: int,
    usuario_actual: Usuario = Depends(require_roles("profesional")),
    db: Session = Depends(get_db),
):
    """Detalle de una cita asignada al profesional autenticado."""
    return get_cita_del_profesional(db, id_cita, usuario_actual.id_usuario)


@router.get("/clinica", response_model=list[CitaVeterinariaResponse])
def list_citas_clinica(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    usuario_actual: Usuario = Depends(require_roles("gestor")),
    db: Session = Depends(get_db),
):
    """Agenda completa de la veterinaria del gestor autenticado.

    Todos los profesionales y todos los estados: es la vista de
    recepcion de la clinica. Solo su veterinaria.
    """
    ficha = get_gestor_by_id_usuario(db, usuario_actual.id_usuario)
    veterinaria = (
        get_veterinaria_by_id(db, ficha.id_veterinaria)
        if ficha is not None
        else None
    )
    if ficha is None or not ficha.activo or veterinaria is None or not veterinaria.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El usuario autenticado no tiene una ficha de gestor",
        )
    return get_citas_by_veterinaria(db, ficha.id_veterinaria, skip=skip, limit=limit)


@router.patch("/{id_cita}/estado", response_model=CitaVeterinariaResponse)
def update_cita_estado(
    id_cita: int,
    estado_data: CitaEstadoUpdate,
    usuario_actual: Usuario = Depends(require_roles("profesional", "gestor")),
    db: Session = Depends(get_db),
):
    """Cambia el estado de una cita.

    El profesional asignado solo edita sus propias citas. El gestor
    gestiona las de su veterinaria (es la recepcion de la clinica).
    El administrador del sistema no toca agendas.
    """
    cita = get_cita_by_id(db, id_cita)
    if cita is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    profesional = get_profesional_by_id(db, cita.id_profesional)
    veterinaria = (
        get_veterinaria_by_id(db, profesional.id_veterinaria)
        if profesional is not None
        else None
    )
    es_profesional_asignado = (
        profesional is not None
        and profesional.activo
        and veterinaria is not None
        and veterinaria.activo
        and profesional.id_usuario == usuario_actual.id_usuario
    )
    if usuario_actual.rol == "gestor":
        get_gestor_del_consultorio(db, usuario_actual, cita)
    elif not es_profesional_asignado:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el profesional asignado o el gestor de la veterinaria puede cambiar el estado de la cita",
        )
    permitidos = TRANSICIONES_CITA.get(cita.estado, set())
    if estado_data.estado not in permitidos:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"No se puede pasar de '{cita.estado}' a '{estado_data.estado}'. "
                f"Transiciones permitidas: {', '.join(sorted(permitidos)) or 'ninguna'}"
            ),
        )
    cita.estado = estado_data.estado
    db.commit()
    db.refresh(cita)
    return cita


@router.get("/{id_cita}/contacto", response_model=CitaContactoResponse)
def get_contacto_de_cita(
    id_cita: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """IDs de contraparte para abrir la conversacion de una cita.

    Solo el cliente de la mascota o el profesional asignado. La contraparte
    profesional puede ser None si el admin todavia no le creo cuenta.
    """
    cita = get_cita_by_id(db, id_cita)
    if cita is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    id_cliente, id_profesional_usuario = participantes_de_cita(db, cita)
    autorizado = (
        usuario_actual.rol == "administrador"
        or id_cliente == usuario_actual.id_usuario
        or id_profesional_usuario == usuario_actual.id_usuario
    )
    if not autorizado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    return CitaContactoResponse(
        id_cita=cita.id_cita,
        id_usuario_cliente=id_cliente,
        id_usuario_profesional=id_profesional_usuario,
        id_profesional=cita.id_profesional,
        id_veterinaria=cita.id_veterinaria,
    )


@router.get("/{id_cita}", response_model=CitaVeterinariaResponse)
def get_cita_detail(
    id_cita: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_cita_del_usuario(db, id_cita, usuario_actual.id_usuario)


@router.patch("/{id_cita}", response_model=CitaVeterinariaResponse)
def update_cita_detail(
    id_cita: int,
    cita_data: CitaVeterinariaUpdate,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Actualiza una cita.

    Cliente: solo citas de sus mascotas (comportamiento original).
    Gestor: reprograma, reasigna el profesional y ajusta motivo/notas
    de las citas de su veterinaria; no puede mover la cita de
    veterinaria ni de mascota, ni cambiar el estado (eso vive en los
    endpoints propios).
    """
    cita = get_cita_by_id(db, id_cita)
    if cita is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cita veterinaria no encontrada",
        )
    datos = cita_data.model_dump(exclude_unset=True)

    if datos.get("estado") is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El estado se cambia en PATCH /citas-veterinarias/{id}/estado",
        )

    if usuario_actual.rol == "gestor":
        get_gestor_del_consultorio(db, usuario_actual, cita)
        if cita.estado in ESTADOS_TERMINALES_CITA:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede modificar una cita completada o cancelada",
            )
        if datos.get("id_veterinaria") is not None and datos["id_veterinaria"] != cita.id_veterinaria:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes mover la cita a otra veterinaria",
            )
        if datos.get("id_mascota") is not None and datos["id_mascota"] != cita.id_mascota:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes cambiar la mascota de la cita",
            )
        id_nuevo_profesional = datos.get("id_profesional", cita.id_profesional)
        if id_nuevo_profesional != cita.id_profesional:
            validar_reasignacion_de_profesional(db, cita, id_nuevo_profesional)
        fecha_objetivo = datos.get("fecha_cita", cita.fecha_cita)
        validar_disponibilidad_profesional(
            db, id_nuevo_profesional, fecha_objetivo, excluir_id_cita=cita.id_cita
        )
        try:
            return update_cita(db, cita, cita_data)
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El profesional ya tiene una cita programada en ese horario",
            )

    # cliente (comportamiento original: mascota del usuario autenticado)
    cita_del_usuario = get_cita_del_usuario(db, id_cita, usuario_actual.id_usuario)
    if cita_del_usuario.estado in ESTADOS_TERMINALES_CITA:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede modificar una cita completada o cancelada",
        )
    id_profesional_objetivo = datos.get("id_profesional", cita_del_usuario.id_profesional)
    fecha_objetivo = datos.get("fecha_cita", cita_del_usuario.fecha_cita)
    validar_referencias_activas(
        db,
        usuario_actual.id_usuario,
        datos.get("id_mascota", cita_del_usuario.id_mascota),
        id_profesional_objetivo,
        datos.get("id_veterinaria", cita_del_usuario.id_veterinaria),
    )
    validar_disponibilidad_profesional(
        db, id_profesional_objetivo, fecha_objetivo, excluir_id_cita=cita_del_usuario.id_cita
    )
    try:
        return update_cita(db, cita_del_usuario, cita_data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El profesional ya tiene una cita programada en ese horario",
        )


@router.delete("/{id_cita}", response_model=CitaVeterinariaResponse)
def cancel_cita(
    id_cita: int,
    usuario_actual: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cancela una cita sin borrarla físicamente."""
    cita = get_cita_del_usuario(db, id_cita, usuario_actual.id_usuario)
    if cita.estado in ESTADOS_TERMINALES_CITA:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede cancelar una cita completada o ya cancelada",
        )
    return cancelar_cita(db, cita)
