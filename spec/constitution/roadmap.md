# Roadmap

_Orden y estado de las features de PeludOS. Cada entrada enlaza a su carpeta en `spec/features/`._

## Hecho ✅

_Plataforma base ya implementada en el repositorio._

- **Base F1-F3 · Plataforma PeludOS** - autenticación JWT, 4 portales por rol (`cliente`, `profesional`, `gestor`, `administrador`), CRUD de mascotas, salud (vacunas, medicamentos, recordatorios), citas con chat, marketplace con carritos/pedidos/reseñas, 17 migraciones Alembic y suites `pytest` + `vitest`.
- **[001 · Integridad DB y migraciones](../features/001-integridad-db-migraciones/spec.md)** - corrección `UPDATE`/`DELETE` y deduplicación en `c1f2a3b4d5e6`, `sqlite_where` en `b8c9d0e1f2a3`, `UNIQUE(id_carrito)` en `pedidos`, `CHECK` constraints, `DateTime(timezone=True)`, índice `(id_veterinaria, fecha_cita)`, soft-delete en `vacunas` y eliminación de índice duplicado en `profesionales.id_usuario`.
- **[002 · Seguridad y reglas de citas veterinarias](../features/002-seguridad-reglas-citas/spec.md)** - bloqueo de `estado` en creación/edición del cliente, máquina de estados en `PATCH /citas-veterinarias/{id}/estado`, bloqueo de cancelación en citas cerradas, control de choque de horarios por profesional (`409` + índice único parcial) y manejo UTC entre Angular y FastAPI.
- **[003 · Concurrencia, precios y ciclo de pedidos](../features/003-concurrencia-precios-pedidos/spec.md)** - bloqueo `with_for_update()` en carrito al hacer checkout y en pedido/productos al cancelar, sincronización de `precio_venta` vigente, registro de `fecha_entrega` en UTC al entregar, exigir `estado_pedido == "entregado"` en reseñas y borrado de `create_pedido` muerto.
- **[004 · Permisos, privacidad y ciclo de vida de cuentas](../features/004-permisos-privacidad-cuentas/spec.md)** - `ProductoPublicoResponse` sin `precio_compra` + `GET /productos/mi-veterinaria` para gestor, restringir `GET /gestores-veterinaria*` a `administrador`, exigir `id_cita` en `POST /mensajes`, sincronizar `GestorVeterinaria.activo`, guardia de último admin en `DELETE /usuarios/me`, bloqueo de cambio de rol con ficha activa, validar fichas/clínicas activas, endurecer `UsuarioCreate`, proteger `calificacion_promedio` y capturar `ValueError` en `security.py`.

## Siguiente 🔜

_Plan de estabilización, corrección de reglas de negocio y optimización derivado de la auditoría técnica. Todos los hallazgos (16 principales y 4 menores) están distribuidos en 6 features secuenciales. Trabajar una feature a la vez._

1. **[005 · Proxy `/api`, buscador y UX de tienda y salud](../features/005-proxy-api-ux-tienda-salud/spec.md)** - eliminar colisión F5 en `/mascotas` y `/pedidos` vía `/api`, convertir `busqueda` a signal en `Tienda`, indicar/filtrar veterinaria en tienda y carrito (con `<img>`), bloquear mezcla temprana al agregar al carrito, quitar polling duplicado/no-cliente, unificar `/mascotas/:id/salud` con `TimelineSalud` reactiva, paginación en listados grandes, invalidación de `ReferenciasService` y limpieza del footer.
2. **[006 · Recordatorios accionables y recurrencia](../features/006-recordatorios-recurrencia/spec.md)** - `POST /recordatorios/{id}/completar` con `notificado`/`fecha_notificacion` y cálculo de próxima ocurrencia según `frecuencia`, fechas UTC, edición de recordatorios vencidos y botón de acción en el frontend.

## Backlog / ideas 💡

_Mejoras futuras compatibles con la constitución, fuera de esta ronda de estabilización._

- **Carrito multi-clínica** - soportar un carrito activo por `(id_usuario, id_veterinaria)` si el negocio decide permitir compras paralelas en varias veterinarias.
- **Notificaciones asíncronas** - worker/cola para enviar avisos por correo o push cuando vence un recordatorio o se reprograma una cita.

> Plantilla para features nuevas: copiar `spec/features/NNN-nombre-feature/` como `spec/features/NNN-slug/` con `spec.md`, `plan.md` y `tasks.md` aprobados antes de tocar código.
