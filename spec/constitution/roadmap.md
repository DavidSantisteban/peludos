# Roadmap

_Orden y estado de las features de PeludOS. Cada entrada enlaza a su carpeta en `spec/features/`._

## Hecho ✅

_Plataforma base ya implementada en el repositorio._

- **Base F1-F3 · Plataforma PeludOS** - autenticación JWT, 4 portales por rol (`cliente`, `profesional`, `gestor`, `administrador`), CRUD de mascotas, salud (vacunas, medicamentos, recordatorios), citas con chat, marketplace con carritos/pedidos/reseñas, 17 migraciones Alembic y suites `pytest` + `vitest`.
- **[001 · Integridad DB y migraciones](../features/001-integridad-db-migraciones/spec.md)** - corrección `UPDATE`/`DELETE` y deduplicación en `c1f2a3b4d5e6`, `sqlite_where` en `b8c9d0e1f2a3`, `UNIQUE(id_carrito)` en `pedidos`, `CHECK` constraints, `DateTime(timezone=True)`, índice `(id_veterinaria, fecha_cita)`, soft-delete en `vacunas` y eliminación de índice duplicado en `profesionales.id_usuario`.
- **[002 · Seguridad y reglas de citas veterinarias](../features/002-seguridad-reglas-citas/spec.md)** - bloqueo de `estado` en creación/edición del cliente, máquina de estados en `PATCH /citas-veterinarias/{id}/estado`, bloqueo de cancelación en citas cerradas, control de choque de horarios por profesional (`409` + índice único parcial) y manejo UTC entre Angular y FastAPI.
- **[003 · Concurrencia, precios y ciclo de pedidos](../features/003-concurrencia-precios-pedidos/spec.md)** - bloqueo `with_for_update()` en carrito al hacer checkout y en pedido/productos al cancelar, sincronización de `precio_venta` vigente, registro de `fecha_entrega` en UTC al entregar, exigir `estado_pedido == "entregado"` en reseñas y borrado de `create_pedido` muerto.
- **[004 · Permisos, privacidad y ciclo de vida de cuentas](../features/004-permisos-privacidad-cuentas/spec.md)** - `ProductoPublicoResponse` sin `precio_compra` + `GET /productos/mi-veterinaria` para gestor, restringir `GET /gestores-veterinaria*` a `administrador`, exigir `id_cita` en `POST /mensajes`, sincronizar `GestorVeterinaria.activo`, guardia de último admin en `DELETE /usuarios/me`, bloqueo de cambio de rol con ficha activa, validar fichas/clínicas activas, endurecer `UsuarioCreate`, proteger `calificacion_promedio` y capturar `ValueError` en `security.py`.
- **[005 · Proxy `/api`, buscador y UX de tienda y salud](../features/005-proxy-api-ux-tienda-salud/spec.md)** - prefijo `/api` + rewrite en nginx/`proxy.conf.json`, `busqueda = signal('')` y filtro/nombre de veterinaria en tienda y carrito (con `<img>`), bloqueo temprano de mezcla en carrito, `cantidadCarrito` compartido sin polling no-cliente ni duplicado, `?id_mascota=` + `TimelineSalud` reactiva + `ngOnInit()`, paginación en listados grandes, `ReferenciasService.limpiar()` y limpieza del footer.
- **[006 · Recordatorios accionables y recurrencia](../features/006-recordatorios-recurrencia/spec.md)** - `POST /recordatorios/{id}/completar` con `with_for_update()`, `notificado`/`fecha_notificacion` en UTC y recurrencia (`diaria`, `semanal`, `mensual`, `anual` con fin de mes y bisiestos), edición de recordatorios vencidos sin reenviar fecha intacta, botón "Completar" y paso automático a historial en `TimelineSalud`.
- **Rediseño Frontend · Cartilla Veterinaria Táctil (`DESIGN.md`, `PRODUCT.md`)** - sistema visual propio (`#F6F3EB` lino, `#1F5E4B` verde pino, `#E86A33` naranja collar, `#F2B705` amarillo chapa, `Fredoka` + `Figtree`), `<app-icon>` (38 SVGs) y `<app-pet-illustration>` (0 emojis como iconos) aplicados en auth, shell y los 4 portales por rol.

## Siguiente 🔜

_Todas las features del plan de estabilización (`001` a `006`) están completadas. Elegir la siguiente desde Backlog o proponer una nueva feature._

## Backlog / ideas 💡

_Mejoras futuras compatibles con la constitución, fuera de esta ronda de estabilización._

- **Carrito multi-clínica** - soportar un carrito activo por `(id_usuario, id_veterinaria)` si el negocio decide permitir compras paralelas en varias veterinarias.
- **Notificaciones asíncronas** - worker/cola para enviar avisos por correo o push cuando vence un recordatorio o se reprograma una cita.

> Plantilla para features nuevas: copiar `spec/features/NNN-nombre-feature/` como `spec/features/NNN-slug/` con `spec.md`, `plan.md` y `tasks.md` aprobados antes de tocar código.
