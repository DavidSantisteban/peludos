# PeludOS Frontend

Aplicación web de PeludOS construida con **Angular 22** (componentes standalone, signals, control flow `@if`/`@for`), **Tailwind CSS 4** y tests con **vitest**. Habla con la API FastAPI de [`/pet-care-backend`](../pet-care-backend).

## Requisitos

- Node.js (LTS) y npm
- La API corriendo en `http://localhost:8000`: desde `pet-care-backend/`, `docker compose up -d` (el front no funciona sin backend)

## Comandos

```bash
npm install        # instalar dependencias

npm start          # dev server en http://localhost:4200
                   # (equivale a: ng serve --proxy-config proxy.conf.json)

npx ng test --watch=false                 # suite completa de tests (vitest)
npx ng test --watch=false \
  --include='**/cita-nueva.spec.ts'       # tests de un solo archivo

npm run build      # build de producción en dist/pet-care-frontend
```

⚠️ `npx vitest run` a secas **no funciona** en este proyecto: los specs usan el TestBed de Angular y necesitan correr a través del builder del CLI (`ng test`). Sin eso da "describe is not defined".

## Docker (producción local)

La imagen se construye en el `docker-compose.yml` del backend (servicio `front`):

```bash
cd ../pet-care-backend
docker compose up -d --build front   # front en http://localhost:4200
```

Cómo funciona la imagen: build multi-stage (`node:26-alpine` → `npm ci` → `npx ng build`) y el resultado servido por `nginx:alpine`. El nginx del contenedor reenvía los prefijos de la API al backend y hace SPA fallback (refrescar `/citas/nueva` no da 404); `index.html` sale con `Cache-Control: no-cache` y los assets con hash con cache inmutable de un año.

La variable `API_URL` (default `http://api:8000`, el servicio de compose) define a dónde apunta el proxy del nginx: es la pieza que hace la imagen portable a la nube (en Azure Container Apps se setea al DNS interno del servicio de API).

`npm start` y el contenedor comparten el puerto 4200 del host: no correr ambos a la vez.

## Cómo se conecta con el backend

- **Proxy de desarrollo**: `proxy.conf.json` reenvía cada prefijo de la API (`/auth`, `/pedidos`, `/productos`...) a `http://localhost:8000`. Las llamadas en el código usan URLs relativas, sin puerto ni dominio.
- **Autenticación**: el token JWT vive en `localStorage` (clave `peludos_token`). El interceptor `core/auth.interceptor.ts` agrega `Authorization: Bearer <token>` a cada request y, ante un 401, cierra la sesión y manda a `/login`.
- **Contrato de tipos**: cada `*.models.ts` dentro de `features/` copia los schemas Pydantic del backend (`app/schemas/`). Ejemplo: `Pedido` en `tienda.models.ts` refleja `PedidoResponse` de `schemas/pedido.py`, incluidos `items` y `cliente_nombre`.

## Estructura

```
src/app/
├── app.ts                  # componente raíz
├── app.routes.ts           # mapa URL → componente (lazy con loadComponent) + guards
├── app.config.ts           # registro global: HttpClient, interceptor, router
├── core/                   # transversal a toda la app
│   ├── auth.service.ts     # token y usuario (signals); login, logout, loadUsuario
│   ├── auth.interceptor.ts # estampa el token en cada request; 401 → logout
│   ├── guards.ts           # authGuard, adminGuard, profesionalGuard, gestorGuard
│   ├── api-error.ts        # traduce el detail de FastAPI a mensaje legible
│   └── referencias.service.ts
└── features/               # una carpeta por dominio de la app
    ├── home/               # portal por rol (cliente, profesional, gestor, admin)
    ├── shell/              # marco con navegación de las vistas privadas
    ├── auth/               # login y registro
    ├── mascotas/           # listado + form de alta/edición
    ├── citas/              # citas, detalle y chat por cita
    ├── salud/              # ficha de salud con secciones reutilizables
    ├── tienda/             # tienda, carrito y pedidos del cliente
    ├── resenas/            # reseñas de servicios (pedidos y citas las usan)
    ├── profesional/        # consultorio del profesional (agenda + pedidos)
    ├── gestor/             # recepción de la clínica (agenda, personal, catálogo, pedidos)
    └── admin/              # panel del administrador (usuarios, veterinarias, gestores)
```

Dentro de cada feature el patrón es siempre el mismo:

| Archivo | Rol |
| --- | --- |
| `pantalla.ts` | Lógica del componente: estado en signals, métodos que llaman al service |
| `pantalla.html` | Plantilla con control flow (`@if`, `@for`) y bindings |
| `pantalla.css` | Estilos del componente (la mayor parte del estilo es Tailwind en el HTML) |
| `pantalla.service.ts` | Un método por endpoint del backend, respuestas tipadas |
| `pantalla.spec.ts` | Tests con TestBed y servicios falsos (vitest) |
| `*.models.ts` | Interfaces que copian los schemas del backend |

El flujo típico: clic → método del componente → service → interceptor (agrega token) → proxy → FastAPI → JSON → signal → Angular re-dibuja.

## Roles y portales

La app es role-aware: un mismo backend, cuatro portales. El rol viene de `GET /usuarios/me` (via `auth.service.ts`) y el router lo exige con guards:

| Rol | Portal |
| --- | --- |
| Cliente | `/` (mascotas, citas, tienda, pedidos) |
| Profesional | `/profesional` |
| Gestor | `/gestor` |
| Administrador | `/admin` |

El detalle de qué puede cada rol está en el [README raíz](../README.md#-roles-y-portales).

## Proyecto académico

Parte del proyecto de Programación Web. Ver [Licencia](../README.md#-licencia).
