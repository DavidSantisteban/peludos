# 004 · Permisos, privacidad y ciclo de vida de cuentas

**Estado:** implementado ✅

## Qué hace

Cierra fugas de información comercial y personal en la API, alinea el ciclo de vida de cuentas con sus fichas laborales y veterinarias, endurece validaciones de registro y limpia defectos de seguridad en autenticación y veterinarias.

## Por qué

`GET /productos` filtra el costo interno (`precio_compra`) de cada clínica a todos los clientes; `GET /gestores-veterinaria` expone datos de personal a clientes; `POST /mensajes` sin `id_cita` permite spamear o enumerar usuarios; `cambiar_activo_usuario` olvida sincronizar `GestorVeterinaria`; `DELETE /usuarios/me` permite desactivar al último administrador; personal o clínicas inactivas todavía pueden operar pedidos/citas; `UsuarioCreate` acepta contraseñas vacías; `VeterinariaUpdate` permite sobreescribir `calificacion_promedio` manualmente; y `security.py` no captura `ValueError` en el claim `sub`.

## Reglas de negocio y alcance

- **Roles afectados:** `cliente`, `profesional`, `gestor`, `administrador`.
- **Invariantes que debe garantizar:**
  - `precio_compra` solo es visible para el `gestor` dueño de esa veterinaria.
  - Los listados/detalles de gestores solo son accesibles para `administrador` (excepto `GET /gestores-veterinaria/me` para el propio gestor).
  - Un mensaje solo puede enviarse dentro de un hilo de cita válida (`id_cita` obligatorio) entre cliente de la mascota y profesional asignado.
  - Nunca puede quedar la plataforma sin al menos un `administrador` activo (incluyendo `DELETE /usuarios/me`).
  - Activar/desactivar un `Usuario` sincroniza tanto su ficha de `Profesional` como la de `GestorVeterinaria`.
  - Un `profesional` o `gestor` con ficha inactiva o cuya `veterinaria` esté inactiva no puede consultar ni operar agenda ni pedidos.
  - No se puede cambiar manualmente el rol de un usuario mientras tenga una ficha laboral activa (`Profesional` o `GestorVeterinaria`).
  - `calificacion_promedio` en `veterinarias` es solo lectura (calculado únicamente desde `resenas`).

## Criterios de aceptación

- [x] `GET /productos` y `GET /productos/{id}` devuelven un schema público sin `precio_compra`; un nuevo endpoint `GET /productos/mi-veterinaria` (solo `gestor`) devuelve los productos de su clínica incluyendo `precio_compra`, y `CatalogoClinica` en Angular lo consume.
- [x] `GET /gestores-veterinaria`, `GET /gestores-veterinaria/veterinaria/{id}` y `GET /gestores-veterinaria/{id}` responden `403` para usuarios que no sean `administrador`.
- [x] `POST /mensajes` exige `id_cita` (o rechaza con `400`/`422` mensajes arbitrarios sin relación) impidiendo mensajería y enumeración entre usuarios sin cita en común.
- [x] `PATCH /usuarios/{id}/activo` sincroniza `GestorVeterinaria.activo` igual que `Profesional.activo`.
- [x] `DELETE /usuarios/me` responde `400` si quien la invoca es el último `administrador` activo, y sincroniza ficha de profesional/gestor si corresponde.
- [x] `PATCH /usuarios/{id}/rol` responde `400` si el usuario tiene una ficha activa de `Profesional` o `GestorVeterinaria`.
- [x] Los endpoints operativos de `pedidos.py` y `citas_veterinarias.py` rechazan operaciones cuando la ficha del profesional/gestor o su veterinaria están inactivas.
- [x] `UsuarioCreate` valida `contrasena` con `validar_contrasena_inicial` (8-72 chars) y longitudes máximas en `nombre_completo` (100) y `telefono` (20).
- [x] `VeterinariaCreate` y `VeterinariaUpdate` no aceptan `calificacion_promedio`.
- [x] `app/core/security.py` captura `(ValueError, TypeError)` al parsear `sub` (devuelve `401`) y no tiene imports duplicados (igual que `usuarios.py`).

## Fuera de alcance

- Recuperación o cambio de contraseña por correo electrónico.
- Paginación de listados (vive en `005-proxy-api-ux-tienda-salud`).
