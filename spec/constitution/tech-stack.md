# Tech stack y convenciones

_Cómo está construido PeludOS y qué reglas debe respetar cada cambio. Ningún `plan.md` debe contradecir este documento._

## Tecnologías

- **Backend:** Python 3.11+, FastAPI 0.115, SQLAlchemy 2.0, Pydantic v2, Alembic 1.13, JWT (`python-jose`) + `bcrypt` (`passlib`).
- **Base de datos:** PostgreSQL 16 (migraciones con Alembic).
- **Frontend:** Angular 22 (standalone components, signals, `inject()`, control flow `@if`/`@for`), TypeScript 6, Tailwind CSS 4.
- **Tests:** `pytest` + `TestClient` en backend (corrido en Docker); `vitest` vía `ng test` en frontend.
- **Despliegue / local:** Docker Compose (`db`, `api` en `:8000`, `front` con nginx en `:4200`).

## Archivos y módulos clave

- `pet-care-backend/app/main.py` - punto de entrada FastAPI, CORS y registro de routers.
- `pet-care-backend/app/core/security.py` - hashing bcrypt, JWT, `get_current_user` y `require_roles`.
- `pet-care-backend/app/models/` - modelos SQLAlchemy (15 tablas).
- `pet-care-backend/app/schemas/` - contratos Pydantic de entrada/salida y validadores compartidos (`validadores.py`).
- `pet-care-backend/app/crud/` - consultas y mutaciones SQLAlchemy.
- `pet-care-backend/app/routers/` - endpoints REST y reglas de autorización/negocio.
- `pet-care-backend/alembic/versions/` - historial lineal de migraciones PostgreSQL.
- `pet-care-backend/tests/` - suite `pytest` por módulo.
- `pet-care-frontend/src/app/core/` - `AuthService`, `authInterceptor`, guards por rol y `ReferenciasService`.
- `pet-care-frontend/src/app/features/` - portales y vistas (`auth`, `shell`, `home`, `mascotas`, `salud`, `citas`, `tienda`, `resenas`, `profesional`, `gestor`, `admin`).
- `pet-care-frontend/proxy.conf.json` y `pet-care-frontend/nginx.conf.template` - proxy HTTP hacia FastAPI en dev y Docker.

## Comandos

- `cd pet-care-backend && docker compose up -d` - levanta PostgreSQL, FastAPI y Angular/nginx.
- `cd pet-care-backend && docker compose exec -T api alembic upgrade head` - aplica migraciones pendientes.
- `cd pet-care-backend && docker compose exec -T api python -m pytest -q` - corre toda la suite backend.
- `cd pet-care-backend && docker compose exec -T api python -m pytest -q tests/test_<modulo>.py` - corre tests de un módulo.
- `cd pet-care-frontend && npm start` - levanta dev-server Angular en `:4200` (apagar contenedor `front` si está arriba).
- `cd pet-care-frontend && npx ng test --watch=false` - corre tests frontend con Vitest.
- `cd pet-care-frontend && npx ng build` - compila y valida tipos TypeScript.

## Modelo de datos e invariantes de dominio

- **Roles (`usuarios.rol`):** `cliente`, `profesional`, `gestor`, `administrador`. Los roles `profesional` y `gestor` solo se asignan al crear la cuenta desde su ficha (`POST /profesionales/{id}/cuenta`, `POST /gestores-veterinaria/{id}/cuenta`).
- **Soft-delete:** `usuarios`, `mascotas`, `veterinarias`, `profesionales`, `gestores_veterinaria`, `productos`, `medicamentos`, `recordatorios` y `resenas` usan columna `activo` (no borrado físico). Desactivar ficha o cuenta debe mantener ambos sincronizados.
- **Un carrito activo por usuario:** índice único parcial `uq_carrito_activo_por_usuario` (`estado = 'activo'`) y una fila por `(id_carrito, id_producto)` en `detalle_carrito`.
- **Pedidos y stock:** cada pedido corresponde a una única `veterinaria` y a un único `id_carrito`. Stock se descuenta al crear el pedido y se repone al cancelar dentro de la misma transacción con bloqueo de filas (`with_for_update()`).
- **Dinero y fechas:** importes siempre en `DECIMAL(10, 2)`. Timestamps deben manejarse con zona horaria (`DateTime(timezone=True)`) y compararse en UTC.
- **Reseñas:** máximo una reseña activa por `(id_usuario, id_pedido)` (`uq_resena_activa_por_pedido`), solo sobre pedidos en estado `entregado`.

## Convenciones

- **Backend:** snake_case, tipado explícito, validaciones de formato en `schemas/` y reglas de pertenencia/estado en `routers/` + constraints en DB.
- **Frontend:** componentes standalone con `signal()` / `computed()` (evitar propiedades mutables leídas dentro de `computed()`), servicios en `features/<modulo>/`, tests `*.spec.ts` junto al archivo.
- **Triage y specs:** antes de codificar cualquier feature, crear `spec/features/NNN-nombre/` con `spec.md`, `plan.md` y `tasks.md`.
- **Tests:** todo cambio de lógica o bug fix incluye test en el mismo commit (`pytest` en backend, `vitest` en frontend).
- **Idioma:** código de dominio, endpoints, mensajes de error y documentación en español.

## Estilo visual

- **Sistema:** Cartilla Veterinaria Táctil (`DESIGN.md`, `.impeccable/design.json`) sobre Tailwind CSS 4 (`pet-care-frontend/src/styles.css`).
- **Paleta:** fondo lino cálido `#F6F3EB` (`--color-canvas`), tarjetas `#FFFFFF` con borde cálido `#E3DAC6`, navegación verde pino `#1F5E4B` (`--color-pine-700`), acción primaria naranja collar `#E86A33` (`--color-collar-500`), acento secundario amarillo chapa `#F2B705` (`--color-tag-500`), tintas `#1D2B27`/`#4C5E58`.
- **Tipografía:** `Fredoka` (display) + `Figtree` (UI con `tabular-nums`).
- **Iconografía:** `<app-icon>` (`src/app/shared/icon/icon.ts`) y `<app-pet-illustration>` (`src/app/shared/pet-illustration/pet-illustration.ts`); 0 emojis como iconos de interfaz.
- **Layout:** contenedor centrado `max-w-6xl`, navegación móvil responsiva, tono juguetón en auth/cliente y densidad serena en `/profesional`, `/gestor` y `/admin`.

## Límites duros

- Nunca commitear ni trabajar directo sobre `main`; usar una rama por tarea y abrir PR.
- Nunca agregar trailers `Co-authored-by` en commits ni subir archivos `.env`.
- Nunca exponer `contrasena_hash` ni `precio_compra` en respuestas públicas o de clientes.
- No añadir dependencias nuevas si la librería estándar, FastAPI, SQLAlchemy o Angular ya resuelven el caso.
- No editar ni revertir cambios locales ajenos sin confirmar primero.
