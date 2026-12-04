# Design System — PeludOS

<!-- impeccable:design-schema 1 -->

## Visual World

**Cartilla Veterinaria Táctil** (`seed:5ac415b606d9f850`, Operate mode).

PeludOS combina el tacto cálido y juguetón de una cartilla física de mascotas (lino claro, verde pino veterinario, naranja collar, amarillo chapa e ilustraciones vectoriales de especies) con claridad operativa en 4 portales por rol. El portal cliente y auth mantienen energía juguetona y aireada; `/profesional`, `/gestor` y `/admin` heredan exactamente los mismos tokens e iconografía con densidad más serena orientada a escaneo rápido.

## Color Tokens (`pet-care-frontend/src/styles.css`)

| Rol | Token | Hex | Uso |
| --- | --- | --- | --- |
| Canvas | `--color-canvas` | `#F6F3EB` | Fondo cálido de toda la aplicación |
| Surface | `--color-surface` | `#FFFFFF` | Tarjetas elevadas y formularios |
| Surface soft | `--color-surface-soft` | `#EFEADF` | Bloques secundarios y fondos neutros |
| Warm border | `--color-border-warm` | `#E3DAC6` | Bordes de tarjetas, inputs y divisores |
| Brand / Nav | `--color-pine-700` | `#1F5E4B` | Cabecera principal, panel de marca, botones clínicos |
| Brand hover | `--color-pine-800` | `#1A5040` | Hover en controles verde pino |
| Brand deep | `--color-pine-900` | `#154033` | Texto de alto contraste sobre tintes menta |
| Brand tint | `--color-pine-100` | `#E2F0EB` | Fondos suaves de badges confirmados/disponibles |
| Primary action | `--color-collar-500` | `#E86A33` | CTAs primarios (Ingresar, Pedir cita, Agregar, Confirmar) |
| Primary hover | `--color-collar-600` | `#D25823` | Hover de acciones primarias |
| Primary tint | `--color-collar-100` | `#FDECE4` | Contenedores de iconos de mascotas/tienda |
| Warm accent | `--color-tag-500` | `#F2B705` | Badges de carrito, estrellas de reseña, acentos de marca |
| Warm tint | `--color-tag-100` | `#FEF6D8` | Fondos de recordatorios próximos y notas |
| Warm ink | `--color-tag-700` | `#7A5600` | Texto AA sobre `--color-tag-100` |
| Ink primary | `--color-ink-900` | `#1D2B27` | Títulos y texto principal |
| Ink secondary | `--color-ink-600` | `#4C5E58` | Subtítulos, descripciones y metadatos |
| Ink muted | `--color-ink-400` | `#6E807A` | Etiquetas auxiliares y fechas secundarias |

## Typography (`pet-care-frontend/src/index.html` + `src/styles.css`)

- **Display:** `Fredoka` (`500`, `600`, `700`), `letter-spacing: -0.015em`, `text-wrap: balance` en `h1`, `h2`, `h3` y precios/horas destacados.
- **Body / UI:** `Figtree` (`400`, `500`, `600`, `700`), con `.tabular` (`font-variant-numeric: tabular-nums`) en horas, fechas, totales, stock y teléfonos.

## Iconography & Illustrations (Zero Emojis)

- **`<app-icon>` (`pet-care-frontend/src/app/shared/icon/icon.ts`):** 38 iconos SVG inline de trazo redondeado (`stroke-width: 1.85`, `24x24`, `aria-hidden="true"`), 0 dependencias npm. Prohibido usar emojis del sistema como iconos de interfaz.
- **`<app-pet-illustration>` (`pet-care-frontend/src/app/shared/pet-illustration/pet-illustration.ts`):** isotipo de marca (`logo`), avatares geométricos por especie (`dog`, `cat`, `pet`) y 5 ilustraciones de estado vacío (`empty-pets`, `empty-citas`, `empty-store`, `empty-cart`, `empty-orders`).

## Reusable Primitives (`src/styles.css`)

- `.peludos-card` / `.peludos-card-interactive` - tarjetas con borde cálido `#E3DAC6`, radio `1.25rem` y elevación suave (nunca tarjetas anidadas).
- `.peludos-btn-primary` (naranja collar), `.peludos-btn-pine` (verde pino), `.peludos-btn-secondary` (superficie blanca con borde cálido).
- `.peludos-input` - inputs y selects con anillo de foco verde pino.
- `.peludos-stamp` - sello redondeado para edad/estado de mascota.
- Superficies del navegador tematizadas: `::selection`, `caret-color`, `:focus-visible`, scrollbars y soporte `prefers-reduced-motion`.
