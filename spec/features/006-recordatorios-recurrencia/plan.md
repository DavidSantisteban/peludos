# 006 · Recordatorios accionables y recurrencia - Plan

_Depende de `001-integridad-db-migraciones` (`DateTime(timezone=True)`) y se integra con el evento de refresco de `005-proxy-api-ux-tienda-salud`._

## Triage

- **Tamaño:** mediano - nuevo endpoint de negocio + lógica pura de recurrencia de fechas + botón y manejo UTC en `recordatorios-section`.
- **Tests:** locales (`test_recordatorios.py` + `recordatorios-section.spec.ts` / `timeline-salud.spec.ts` + `ng build`) - acotado al módulo de recordatorios.

## Enfoque

Implementar la aritmética de fechas con la librería estándar de Python (`calendar.monthrange` + `timedelta`, sin agregar `python-dateutil`), ejecutar marcado + creación del siguiente recordatorio en una sola transacción SQLAlchemy y reutilizar `toUtcIso` / `toDatetimeLocal` de `features/citas/fecha.ts` (moviéndolo a `core/fecha.ts` si ambos módulos lo comparten).

## Implementación

1. **Backend (`pet-care-backend/app/schemas/recordatorio.py`, `app/crud/recordatorio.py`, `app/routers/recordatorios.py`):**
   - Normalizar `_ahora_para` a UTC en `app/schemas/recordatorio.py`.
   - Añadir schema `RecordatorioCompletarResponse(recordatorio: RecordatorioResponse, siguiente: Optional[RecordatorioResponse] = None)`.
   - Implementar función pura `calcular_proxima_fecha(fecha_base: datetime, frecuencia: str) -> datetime` usando `calendar.monthrange` para `mensual` y `anual`.
   - Implementar `completar_recordatorio(db, recordatorio)` con bloqueo `with_for_update()` sobre la fila: si `recordatorio.notificado` ya es `True`, lanzar `400`; si no, fijar `notificado = True`, `fecha_notificacion = datetime.now(timezone.utc)` y, si `frecuencia` está en `("diaria", "semanal", "mensual", "anual")`, insertar el siguiente recordatorio en el mismo `commit()`.
   - Exponer `POST /recordatorios/{id_recordatorio}/completar` en `app/routers/recordatorios.py`.
2. **Frontend (`pet-care-frontend/src/app/features/salud/`):**
   - `salud.service.ts` - añadir `completarRecordatorio(id: number)`.
   - `recordatorios-section.ts` y `recordatorios-section.html` - convertir `fecha_programada` a UTC al enviar, guardar la fecha original al abrir edición para omitirla en `PATCH` si no cambió, añadir botón "Completar" en recordatorios con `!r.notificado` y emitir `(cambio)` tras completar.
   - `timeline-salud.ts` - excluir de `vencido` los recordatorios ya `notificado === true` (pasan al historial).
3. **Tests:**
   - `pet-care-backend/tests/test_recordatorios.py` - pruebas de `completar` en `unica`, `diaria`, `semanal`, `mensual` (31 enero -> 28 febrero), `anual` (29 feb), doble completado `400`, edición de vencido y offset UTC-5.
   - `pet-care-frontend/src/app/features/salud/timeline-salud/timeline-salud.spec.ts` y spec de `recordatorios-section`.

## Decisiones

- **Sin dependencias nuevas (`calendar.monthrange` en stdlib)** - 12 líneas testeables resuelven meses y años bisiestos sin añadir paquetes a `requirements.txt`.
- **Si un recordatorio recurrente llevaba días vencido, calcular la siguiente ocurrencia desde `max(fecha_programada, ahora)`** - evita generar una cadena de recordatorios nacidos en el pasado.

## Riesgos y mitigación

- **Doble clic en "Completar":** protegido por `with_for_update()` en backend (`400` en el segundo intento) y flag de estado en vuelo en el componente Angular.
