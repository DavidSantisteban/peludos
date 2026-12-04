# 005 · Proxy `/api`, buscador y UX de tienda y salud - Tareas

- [ ] Crear rama `fix-proxy-api-ux-tienda-salud` desde `origin/main`.
- [ ] Agregar interceptor de prefijo `/api` en `pet-care-frontend/src/app/core/` y actualizar `proxy.conf.json` + `nginx.conf.template`.
- [ ] Bloquear mezcla de veterinarias en `POST /carritos/{id}/detalles` (`pet-care-backend/app/routers/carritos.py`).
- [ ] Corregir `busqueda = signal('')`, añadir filtro/nombre de veterinaria en `tienda.ts`/`tienda.html`, renderizar `<img>` y nombres en `carrito.html`.
- [ ] Centralizar `cantidadCarrito` en `TiendaService`, limitar carga inicial a `esCliente()`, quitar polling duplicado en `tienda.ts`, pausar polling en `document.hidden` y limpiar texto del footer en `shell.html`.
- [ ] Añadir `?id_mascota=` opcional en `/vacunas`, `/medicamentos` y `/recordatorios`, mover cargas a `ngOnInit()` y sincronizar `TimelineSalud` ante cambios.
- [ ] Añadir `skip`/`limit` en `/pedidos/todos`, `/productos`, `/citas-veterinarias/clinica`, paginación UI en `admin/usuarios` y `limpiar()` en `ReferenciasService`.
- [ ] Actualizar y añadir tests backend (`pytest`) y frontend (`ng test --watch=false`, `ng build`).
- [ ] Validar criterios de aceptación, actualizar `spec/constitution/roadmap.md` y abrir PR.
