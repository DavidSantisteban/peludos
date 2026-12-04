---
version: 1
slug: "pet-care-frontend-src"
primary_target: "pet-care-frontend/src"
related_targets: []
---

# PeludOS Frontend (pet-care-frontend)

- **Scope:** toda la SPA Angular (`auth`, `shell`, portal `cliente`, `/profesional`, `/gestor`, `/admin`).
- **Visitor mode:** Operate.
- **Audience & job:** dueños de mascotas que gestionan fichas, salud, citas y compras por clínica; personal clínico y gestores que operan agendas y despachos diarios.
- **Constraints:** Angular 22 standalone + Tailwind CSS 4, componente `<app-icon>` SVG propio sin dependencias npm nuevas, 0 emojis como iconos, 100% de tests `vitest` y `ng build` en verde.

## Direction contract

- **THESIS:** PeludOS se comporta como una cartilla veterinaria táctil y juguetona que hace inmediato el cuidado diario del dueño de mascota y ágil la operación clínica, rechazando la plantilla gris-esmeralda con emojis del sistema.
- **OWN-WORLD:** Fondo lino cálido `#F6F3EB`, navegación comprometida en verde pino `#1F5E4B`, acento primario naranja collar `#E86A33` y secundario amarillo chapa `#F2B705`, superficies `#FFFFFF` con borde cálido `#E5DEC9`, tipografía `Fredoka` (display) + `Figtree` (UI con números tabulares), `<app-icon>` de trazo redondeado uniforme e ilustraciones SVG propias por especie.
- **STORY:** Al entrar, el cliente identifica en 2 segundos su próxima cita, recordatorios y accesos a mascotas/tienda/citas; el personal clínico escanea su agenda de hoy y pedidos sin ornamento innecesario.
- **FIRST VIEWPORT:** Cabecera verde pino con isotipo SVG de PeludOS y navegación responsiva; debajo, saludo en `Fredoka`, grilla de accesos con iconos SVG en contenedores tintados, bloque protagonista de próxima cita con acción primaria y lista de recordatorios con urgencia clara.
- **FORM:** Cartilla Veterinaria Táctil, posición 1 (pick), `seed:5ac415b606d9f850`.
- **FINISH:** unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance.
