# 005 · Proxy `/api`, buscador y UX de tienda y salud

**Estado:** implementado ✅

## Qué hace

Resuelve la colisión de rutas al recargar Angular en `/mascotas` y `/pedidos`, repara el buscador del marketplace, identifica y filtra veterinarias en tienda y carrito, elimina tráfico redundante de polling y salud, añade paginación en listados grandes y mantiene sincronizadas las vistas reactivas.

## Por qué

Hoy pulsar F5 en `/mascotas`, `/mascotas/:id/salud` o `/pedidos` devuelve JSON crudo desde FastAPI; escribir en el buscador de `Tienda` no filtra nada porque `busqueda` no es un `signal`; la tienda no indica de qué veterinaria es cada producto y `carrito.html` deja un cuadro vacío si hay `imagen_url`; `Shell` hace polling de carrito cada 15s para roles sin tienda y `Tienda` lo duplica; `/mascotas/:id/salud` dispara 6 requests y su línea de tiempo no se actualiza tras editar; `ReferenciasService` nunca se invalida; y faltan límites de paginación en listados crecientes.

## Reglas de negocio y alcance

- **Roles afectados:** `cliente`, `profesional`, `gestor`, `administrador`.
- **Invariantes que debe garantizar:**
  - Cualquier ruta del frontend Angular soporta recarga directa (F5) y enlaces profundos sin colisionar con la API.
  - Todo producto en tienda y carrito identifica la veterinaria real (por nombre) y no se mezclan clínicas al agregar al carrito (`400` con aviso claro antes de llegar al checkout).
  - Solo el rol `cliente` crea o consulta carrito desde el shell; el contador se actualiza reactivamente tras mutaciones.
  - En `/mascotas/:id/salud`, agregar, editar o borrar una vacuna, medicamento o recordatorio actualiza `TimelineSalud` en la misma vista sin recargar.
  - Al cerrar sesión o modificar clínicas/personal, `ReferenciasService` se invalida.

## Criterios de aceptación

- [x] Todas las peticiones de `HttpClient` en Angular pasan por el prefijo `/api` y tanto `nginx.conf.template` como `proxy.conf.json` reescriben `/api/*` hacia FastAPI; recargar `/mascotas`, `/mascotas/1/salud` y `/pedidos` devuelve `index.html`.
- [x] En `Tienda`, escribir en el buscador filtra `visibles()` en tiempo real (`busqueda = signal('')`), cada tarjeta indica el nombre de la veterinaria y existe filtro por veterinaria.
- [x] `POST /carritos/{id}/detalles` rechaza con `400` agregar un producto de una veterinaria distinta a la que ya está en el carrito activo; `carrito.html` renderiza `<img>` cuando existe `imagen_url` y enseña el nombre de la veterinaria en lugar de `#N`.
- [x] `Shell` solo consulta el carrito si `auth.esCliente()`, `Tienda` elimina su `setInterval` duplicado, el contador del carrito vive en un `signal` de `TiendaService` y el polling de mensajes se pausa si `document.hidden === true`.
- [x] Backend acepta `?id_mascota=` opcional en `GET /vacunas`, `GET /medicamentos` y `GET /recordatorios`; `/mascotas/:id/salud` realiza una sola carga por recurso, `RecordatoriosSection` carga en `ngOnInit()` (no en `constructor()`), y cualquier alta/edición/baja refresca `TimelineSalud`.
- [x] `GET /pedidos/todos`, `GET /productos` y `GET /citas-veterinarias/clinica` soportan `skip`/`limit` acotados y `/admin/usuarios` incluye controles de paginación (Anterior / Siguiente).
- [x] `ReferenciasService.limpiar()` se invoca en `AuthService.logout()` y tras crear/editar/desactivar clínicas o personal.
- [x] Se actualiza el pie de página en `shell.html:91` quitando el texto obsoleto `"Fase F1 (base)"`.
- [x] `pytest`, `ng test --watch=false` y `ng build` pasan en verde.

## Fuera de alcance

- Carrito multi-clínica simultáneo (se adopta la regla de un carrito de una sola clínica por vez; evaluable más adelante si cambia el modelo de checkout).
- Recordatorios recurrentes y botón de completar (vive en `006-recordatorios-recurrencia`).
