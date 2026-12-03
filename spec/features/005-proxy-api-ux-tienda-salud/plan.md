# 005 · Proxy `/api`, buscador y UX de tienda y salud - Plan

## Triage

- **Tamaño:** grande - toca proxy/nginx, interceptor HTTP global, tienda/carrito, ficha de salud, paginación backend/frontend y caché de referencias.
- **Tests:** suite completa (`pytest` + `ng test --watch=false` + `ng build`) - el prefijo `/api` atraviesa toda la comunicación HTTP del frontend.

## Enfoque

Introducir el prefijo `/api` en un único interceptor de Angular (`apiPrefixInterceptor`) para no modificar manualmente cada servicio (y mantener pruebas unitarias limpias), reescribir `/api/` -> `/` en `nginx.conf.template` y `proxy.conf.json` sin romper clientes externos/Postman que llaman a FastAPI directo en `:8000`, y simplificar el estado reactivo de carrito y salud con signals compartidos.

## Implementación

1. **Prefijo `/api` y proxy SPA:**
   - `pet-care-frontend/src/app/core/auth.interceptor.ts` (o nuevo `api-prefix.interceptor.ts` en `app.config.ts`) - anteponer `/api` a URLs relativas que empiecen por `/`.
   - `pet-care-frontend/proxy.conf.json` - reemplazar las 16 reglas sueltas por una sola regla `"/api"` con `pathRewrite: { "^/api": "" }`.
   - `pet-care-frontend/nginx.conf.template` - reemplazar el regex de 16 prefijos por `location /api/ { rewrite ^/api/(.*)$ /$1 break; proxy_pass ${API_URL}; ... }`.
2. **Marketplace y carrito (`backend` + `frontend`):**
   - `pet-care-backend/app/routers/carritos.py` - en `add_detail_to_my_carrito`, verificar que los ítems ya existentes en el carrito pertenezcan al mismo `producto.id_veterinaria`; si difiere, responder `400`.
   - `pet-care-frontend/src/app/features/tienda/tienda.service.ts` - exponer `cantidadCarrito = signal(0)` y actualizarlo en `refrescarCantidad()`, `agregar()`, `cambiarCantidad()`, `quitar()`, `abandonar()`, `checkout()` y `limpiar()` al salir.
   - `pet-care-frontend/src/app/features/tienda/tienda.ts` y `tienda.html` - cambiar `busqueda = signal('')`, añadir `filtroVeterinaria = signal<number | null>(null)`, inyectar `ReferenciasService` para nombre de clínica en cada tarjeta y quitar el `setInterval` duplicado.
   - `pet-care-frontend/src/app/features/tienda/carrito.ts` y `carrito.html` - inyectar `ReferenciasService`, renderizar `<img>` cuando hay `imagen_url` y usar nombres de veterinarias.
   - `pet-care-frontend/src/app/features/shell/shell.ts` y `shell.html` - leer `tiendaService.cantidadCarrito()`, consultar carrito inicial solo si `auth.esCliente()`, pausar polling de mensajes si `document.hidden`, y actualizar el texto del footer (`shell.html:91`).
3. **Ficha de salud (`backend` + `frontend`):**
   - `pet-care-backend/app/routers/{vacunas,medicamentos,recordatorios}.py` y `app/crud/{vacuna,medicamento,recordatorio}.py` - aceptar `id_mascota: Optional[int] = Query(None)`.
   - `pet-care-frontend/src/app/features/salud/` - pasar `idMascota` en las consultas, mover la carga de `recordatorios-section.ts`, `vacunas-section.ts`, `medicamentos-section.ts` y `timeline-salud.ts` a `ngOnInit()`, emitir evento `(cambio)` desde las 3 secciones hacia `salud.ts` para refrescar `TimelineSalud` (o centralizar la carga en `Salud`).
4. **Paginación e invalidación de referencias:**
   - `pet-care-backend/app/routers/{pedidos,productos,citas_veterinarias}.py` y `crud/` - añadir `skip: int = Query(0, ge=0)` y `limit: int = Query(100, ge=1, le=200)` manteniendo compatibilidad por defecto.
   - `pet-care-frontend/src/app/features/admin/usuarios/usuarios.ts` - añadir estado de página (`skip`, `limit`, `hayMas`) con botones Anterior/Siguiente.
   - `pet-care-frontend/src/app/core/referencias.service.ts` + `auth.service.ts` + `admin/veterinarias` + `gestor/personal` - añadir `limpiar()` e invocarlo en `logout()` y tras mutaciones.
5. **Tests:**
   - `test_carritos.py`, `test_vacunas.py`, `test_medicamentos.py`, `test_recordatorios.py`, `test_pedidos.py`, `test_productos.py`.
   - `tienda.spec.ts`, `tienda.service.spec.ts`, `referencias.service.spec.ts`, `timeline-salud.spec.ts`, `usuarios.spec.ts`.

## Decisiones

- **Rewrite `/api/` -> `/` en proxy/nginx en vez de cambiar los prefijos de FastAPI** - mantiene intactos todos los tests de FastAPI, la documentación Swagger y la colección de Postman/Newman contra `:8000`, mientras elimina la colisión con el router SPA de Angular.
- **Rechazar mezcla de clínicas al agregar al carrito (`400`)** - evita que el cliente arme un carrito inválido y elimina el callejón sin salida en `/carrito`.

## Riesgos y mitigación

- **Tests de servicios Angular con `HttpTestingController`:** si el prefijo `/api` vive en un interceptor registrado en `app.config.ts`, los tests unitarios de servicios individuales que no registran el interceptor siguen probando rutas sin `/api` (agregar un spec dedicado para el interceptor).
- **Tests backend existentes que mezclan dos clínicas en el mismo carrito para probar error en `POST /pedidos`:** revisar `test_pedidos.py` y `test_carritos.py` y ajustar el test de mezcla al endpoint `POST /carritos/{id}/detalles` (manteniendo la defensa en `POST /pedidos` como doble capa).
