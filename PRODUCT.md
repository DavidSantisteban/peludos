# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Cliente (dueño de mascotas):** gestiona sus mascotas, vacunas, medicamentos y recordatorios, agenda citas con un profesional específico, chatea sobre cada cita y compra productos en el marketplace de cada veterinaria. Usa la app desde móvil y escritorio en momentos cotidianos (sala de espera, casa, paseos).
- **Profesional (veterinario/especialista):** opera su consultorio diario (`/profesional`): agenda del día, cambios de estado clínico, chat con clientes y despacho de pedidos de su clínica.
- **Gestor (recepción/encargado de clínica):** administra la operación completa de su veterinaria (`/gestor`): agenda de todo el equipo (reprogramar/reasignar), personal, catálogo y despacho de pedidos.
- **Administrador:** gestiona infraestructura (`/admin`): usuarios y roles base, veterinarias, gestores y supervisión de pedidos en solo lectura.

## Product Purpose

PeludOS centraliza el cuidado cotidiano de mascotas y la operación diaria de clínicas veterinarias en una sola aplicación web multi-clínica. El éxito se mide en que el dueño resuelva en segundos su próxima cita, recordatorio o compra por veterinaria, y en que cada clínica opere su agenda y pedidos con claridad y sin errores de aislamiento.

## Positioning

Combina la ficha de salud y agenda personal del dueño de mascota con el portal operativo de cada clínica veterinaria y su tienda propia, manteniendo separación estricta por `id_veterinaria` y cierre del ciclo de entrega confirmado por el cliente.

## Operating Context

- Aplicación web SPA en Angular 22 (standalone components, signals, Tailwind CSS 4) servida detrás de nginx con prefijo `/api` hacia FastAPI + PostgreSQL 16.
- Entorno de uso dual: móvil y laptop iluminados en casa o clínica para clientes; monitores de escritorio durante jornadas continuas para recepción y veterinarios.
- Todo el contenido, etiquetas y mensajes están en español.

## Capabilities and Constraints

- 4 portales con guards por rol: `/` (cliente), `/profesional`, `/gestor`, `/admin`, más `/login` y `/registro`.
- Reemplazar todos los emojis usados como iconos (~100 ocurrencias) por un componente Angular standalone `<app-icon>` con SVGs vectoriales limpios e ilustraciones SVG propias, sin agregar dependencias npm nuevas.
- Rediseño integral por fases manteniendo intacta toda la lógica de negocio, rutas, servicios y contratos API existentes.
- Debe mantener en verde la suite `vitest` (`npx ng test --watch=false`) y el build de producción (`npx ng build`).

## Brand Commitments

- Nombre de producto: **PeludOS**.
- Dirección emocional pedida explícitamente por el dueño del proyecto: **estilo juguetón acorde al contexto de una aplicación de mascotas**, eliminando el aspecto genérico de plantilla ("AI slop") y prohibiendo emojis como iconos de interfaz.
- Calibración por portal confirmada: energía juguetona y cálida en `/login`, `/registro` y portal cliente (`/`), y la misma identidad visual (paleta, tipografía e iconos) pero más serena y densa en `/profesional`, `/gestor` y `/admin` para escaneo rápido.

## Evidence on Hand

- Aplicación funcional completa con datos de demostración (`pet-care-backend/scripts/demo_seed.py`), 2 veterinarias, personal, catálogo, mascotas, historial de salud, citas y pedidos.
- No hay fotografías propias de mascotas ni ilustraciones raster externas; las ilustraciones de marca, especies y estados vacíos se construyen como SVGs vectoriales limpios.

## Product Principles

- **Claridad operativa primero:** en cada vista, la acción o dato principal (próxima cita, recordatorio vencido, agenda de hoy, estado de pedido) se lee en menos de 2 segundos.
- **Personalidad sin disfraz:** lo juguetón vive en la paleta comprometida, la tipografía con carácter, la iconografía/ilustración vectorial de mascotas y el ritmo visual, nunca en ruido que entorpezca la tarea.
- **Consistencia entre portales:** un único sistema de tokens y componentes sirve al dueño de mascota y al equipo clínico ajustando densidad, no rompiendo la marca.
- **Cero dependencias innecesarias:** SVGs vectoriales y CSS/Tailwind 4 nativo resuelven iconos, ilustraciones y movimiento respetando `prefers-reduced-motion`.

## Accessibility & Inclusion

- Contraste mínimo WCAG AA (4.5:1 en texto normal, 3:1 en texto grande y controles).
- Estados de foco visibles para navegación por teclado, `aria-label` en botones de icono y respeto a `prefers-reduced-motion`.
- Responsive real en móvil (375px), tablet (768px) y escritorio (1280px+).
