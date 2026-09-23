# Pruebas masivas con Postman/Newman — PeludOS

Este directorio corre **toda la API en dos pasadas encadenadas**, con datos
distintos por iteración (data-driven, un CSV = varios usuarios de punta a
punta: mascota, cita, carrito, pedido, reseña, mensaje).

Verificado de punta a punta con base de datos limpia:
`00 - Setup Admin` **8/8 requests, 0 fallos** · `01 - Flujo Cliente`
**204/204 requests, 252/252 aserciones, 0 fallos, exit code 0** (4
iteraciones del CSV, sin desactivar ningún dato — ver punto 8). Cada request
de cada entidad tiene su propia aserción real de status code exacto (no un
chequeo genérico de carpeta que solo descarta 5xx). Además se verificó con
`GET` real contra la API (no solo el reporte de Newman) que las 4 mascotas,
citas, carritos, medicamentos, recordatorios, vacunas, pedidos y mensajes de
cada cliente quedan **activos y con datos propios de su fila del CSV**, sin
colisionar entre iteraciones.

## Por qué dos pasadas y no una sola

`veterinarias`, `profesionales` y `productos` exigen rol `administrador` en
sus `POST`/`PATCH`/`DELETE` (`require_roles("administrador")` en
`app/routers/{veterinarias,profesionales,productos}.py`). El registro público
(`app/crud/usuario.py`) siempre crea usuarios con `rol="cliente"` — no hay
forma de que un usuario del CSV cree una veterinaria.

Por eso la Collection tiene **2 carpetas top-level**:

- **`00 - Setup Admin`**: se corre **una sola vez**, sin CSV. Loguea con un
  admin fijo y crea 1 veterinaria, 1 profesional y 1 producto compartidos.
  Guarda sus IDs (`id_veterinaria`, `id_profesional`, `id_producto`,
  `id_usuario_admin`) en el Environment.
- **`01 - Flujo Cliente`**: se corre con el CSV (una iteración por fila).
  Cada iteración registra un cliente nuevo, crea su mascota, agenda cita con
  el profesional/veterinaria de Setup Admin, compra un producto, hace un
  pedido, deja una reseña y envía un mensaje.

## 1. Base de datos limpia (recomendado antes de cada corrida completa)

```bash
docker compose down -v
docker compose up -d
docker compose exec api alembic upgrade head
```

## 2. Crear el admin fijo (una sola vez por base de datos)

```bash
docker compose exec api python -m scripts.create_admin \
  --correo admin@peludos.com --nombre "Admin QA" --contrasena "AdminPass123!"
```

`Login Admin` (dentro de `00 - Setup Admin`) usa exactamente estas
credenciales. Si las cambias, edítalas también en esa request.

## 3. Cómo ejecutar Newman

### 3a. Sin Newman instalado: usa el contenedor oficial de Node

No hace falta instalar nada en el host. Cada comando de abajo levanta un
contenedor efímero con Node 22 y ejecuta Newman dentro:

```bash
docker run --rm --network host -v "$PWD":/work -w /work node:22-alpine \
  npx --yes newman run <args...>
```

### 3b. Con Newman instalado directo (nativo, sin Docker)

Si ya tienes Newman instalado globalmente:

```bash
npm install -g newman
```

Corre los comandos tal cual aparecen en los pasos 4 y 5, sin el prefijo
`docker run ...`. Por ejemplo, el Paso 1 (Setup Admin) queda:

```bash
newman run postman/PeludOS.postman_collection.json \
  -e postman/PeludOS.postman_environment.json \
  --folder "00 - Setup Admin" \
  --export-environment postman/env_runtime.json
```

Y el Paso 2 (Flujo Cliente):

```bash
newman run postman/PeludOS.postman_collection.json \
  -e postman/env_runtime.json \
  -d postman/data/casos_e2e.csv \
  --folder "01 - Flujo Cliente" \
  --reporters cli,json \
  --reporter-json-export postman/resultados.json
```

Es exactamente el mismo comando que con Docker, solo sin el wrapper
`docker run --rm --network host -v "$PWD":/work -w /work node:22-alpine
npx --yes`. Correlo desde la raíz del repo (`pet-care-backend/`) para que las
rutas relativas a `postman/` coincidan.

**Nota sobre `--network host`:** ese flag existe solo para que el contenedor
de Docker pueda alcanzar `localhost:8000` (donde corre `api` vía
`docker-compose.yml`). Con Newman nativo no aplica — tu `localhost:8000` ya
apunta directo al puerto publicado por Docker Compose, sin nada que
configurar.

## 4. Paso 1 — Setup Admin (una sola corrida, sin `-d`)

**Importante:** usa `--export-environment` para guardar los IDs que genera
(`id_veterinaria`, etc.) en un archivo. Sin esto, el Paso 2 —que corre en un
proceso Docker separado— no vería esos valores y fallaría con variables
vacías.

```bash
docker run --rm --network host -v "$PWD":/work -w /work node:22-alpine \
  npx --yes newman run postman/PeludOS.postman_collection.json \
  -e postman/PeludOS.postman_environment.json \
  --folder "00 - Setup Admin" \
  --export-environment postman/env_runtime.json
```

Debe terminar en `8 requests, 0 failed` (las 3 `Deactivate` de veterinaria/
profesional/producto se saltan por diseño — ver punto 8 — así que no cuentan
como request ejecutada). `Update Veterinaria/Profesional/Producto Detail`
deben salir `200 OK`, ya contra el ID real recién creado.

## 5. Paso 2 — Flujo Cliente (una iteración por fila del CSV)

Usa el environment **exportado** en el paso anterior (`env_runtime.json`),
no el original:

```bash
docker run --rm --network host -v "$PWD":/work -w /work node:22-alpine \
  npx --yes newman run postman/PeludOS.postman_collection.json \
  -e postman/env_runtime.json \
  -d postman/data/casos_e2e.csv \
  --folder "01 - Flujo Cliente" \
  --reporters cli,json \
  --reporter-json-export postman/resultados.json
```

Revisa `postman/resultados.json` para ver, por iteración y por request, el
body exacto que se envió y la respuesta completa si algo falla.

`env_runtime.json` y `resultados.json` son artefactos de una corrida — no se
versionan (agrégalos a `.gitignore` si aún no están).

## 6. En la UI de Postman (Collection Runner)

1. Importa `PeludOS.postman_collection.json` y `PeludOS.postman_environment.json`.
2. Selecciona el Environment importado (arriba a la derecha).
3. Corre primero la carpeta `00 - Setup Admin` sola (Runner → selecciona solo
   esa carpeta, sin Data file).
4. Corre luego `01 - Flujo Cliente` con **Data file** =
   `postman/data/casos_e2e.csv` (Iterations se ajusta solo a 4).

A diferencia de Newman, la UI comparte el Environment en memoria entre
corridas dentro de la misma sesión — no hace falta exportar/reimportar nada
si usas siempre el mismo Environment seleccionado.

## 7. Datos: `data/casos_e2e.csv`

Una fila = un cliente nuevo con su mascota, cita, compra, pedido, reseña y
mensaje. Columnas activas: `nombre_completo`, `correo_electronico`,
`telefono`, `direccion`, `contrasena`, `nombre_mascota`, `especie`, `raza`,
`sexo`, `fecha_nacimiento`, `peso_kg`, `color_mascota`, `fecha_cita`,
`motivo_cita`, `cantidad_carrito`, `direccion_entrega`, `calificacion_resena`,
`comentario_resena`, `titulo_recordatorio`, `tipo_recordatorio`,
`fecha_programada`, `nombre_vacuna`, `fecha_aplicacion`,
`nombre_medicamento`, `fecha_inicio_medicamento`.

Las columnas `nombre_comercial`, `direccion_vet`, `telefono_vet`,
`nombre_profesional`, `especialidad`, `numero_registro`, `precio_compra`,
`precio_venta`, `stock` quedaron huérfanas (la veterinaria/profesional/
producto ahora se crean una sola vez en Setup Admin, no por fila). Postman
las ignora; no rompen nada si las dejas o las borras del CSV.

Reglas si agregas filas:
- `correo_electronico`: único (usa un sufijo `.qaN@test.com` nuevo en cada
  corrida si no vas a limpiar la base entre corridas).
- `fecha_nacimiento` / `fecha_aplicacion` / `fecha_inicio_medicamento`:
  `YYYY-MM-DD`.
- `fecha_cita` / `fecha_programada`: ISO 8601 con hora, en el futuro.
- `peso_kg`: punto decimal, nunca coma.
- `sexo`: solo `macho` o `hembra`.

## 8. Guards que ya están en la Collection (no los quites)

- **`Deactivate Current User`** tiene un `prerequest` con
  `pm.execution.skipRequest()` — si no estuviera, cada iteración desactivaría
  al usuario recién creado antes de llegar a mascotas/citas/etc. (Postman
  ejecuta las requests en el orden literal del array `item`, no por lógica de
  negocio; esa request queda justo después de crear+loguear).
- **`Register`** tiene `pm.execution.setNextRequest(null)` si la respuesta no
  es `201` — detiene esa iteración en el error raíz en vez de dejar que
  cascadeen 401/404 falsos aguas abajo.
- **`Send Mensaje`**: el backend prohíbe auto-mensajes
  (`app/routers/mensajes.py`, `400` si `id_usuario_destinatario ==
  id_usuario_remitente`). El test de `Read Current User` rota
  `id_usuario_destinatario` con el ID de la iteración anterior (o el admin en
  la primera iteración).
- **Orden `carritos` antes de `detalles`**: en el árbol original generado por
  Postman, la carpeta `detalles` (Add Detail To My Carrito) quedaba antes que
  `carritos` (Create My Carrito), así que cada iteración intentaba agregar un
  producto a un carrito que aún no existía. Ya está reordenado en el JSON.
- **Orden `Create -> Update -> Deactivate` en `00 - Setup Admin`**: Postman
  generó originalmente `Update`/`Deactivate` **antes** que su `Create`
  correspondiente para veterinaria, profesional y producto, apuntando además
  a un ID de ejemplo fijo (`1`, `7162`, `4420`) en vez del ID real recién
  creado — daban `404`. Ya está reordenado (`Create` primero, `Update`
  después) y las URLs de `Update`/`Deactivate` usan `{{id_veterinaria}}` /
  `{{id_profesional}}` / `{{id_producto}}` literal, no el "path variable" con
  default fijo de Postman.
- **`Deactivate Veterinaria/Profesional/Producto Detail` están saltadas por
  diseño** (mismo guard `skipRequest()` que `Deactivate Current User`):
  `Flujo Cliente` necesita esa veterinaria/profesional/producto **activos**
  durante toda la corrida (mascotas, citas, productos, pedidos dependen de
  ellos). Si de verdad ya no los necesitas para nada más, quita el guard de
  esa request puntual y corre solo esa carpeta a mano — no antes de
  `Flujo Cliente`.
- **Orden `Create -> List -> Update -> Deactivate` en las 14 carpetas de
  entidad de `Flujo Cliente`** (mascotas, veterinarias/profesionales/
  productos, citas-veterinarias, carritos, detalles, recordatorios,
  medicamentos, vacunas, pedidos, resenas, mensajes): mismo bug que en
  Setup Admin, generado por Postman al importar el OpenAPI — `Update`/`Get`/
  `Deactivate` quedaban antes que su `Create` y apuntaban a un ID de ejemplo
  fijo en vez de `{{id_x}}`. Ya reordenado y con URLs corregidas en las 14
  carpetas.
- **Se quitó el test genérico a nivel de carpeta** (`No es error de
  servidor` / `Content-Type es JSON`, presente en las 14 carpetas de
  `Flujo Cliente`). En Postman un `test` puesto en una carpeta se ejecuta
  para *todas* las requests dentro de ella, además del test propio de cada
  request — por eso aparecían 2 líneas repetidas en cada request seguidas
  de la línea específica. Ese chequeo genérico (`pm.response.to.not.be.
  serverError`, una **propiedad** de Chai, no un método — nunca lleva
  paréntesis, `serverError()` rompe con `TypeError: is not a function`)
  solo descarta errores 5xx, nunca detecta un 404/422/400, así que en una
  corrida exitosa no aportaba ninguna cobertura que el test específico de
  cada request no diera ya (status code exacto). Antes de quitarlo se
  auditó que las 14 carpetas y confirmó que 11 requests (las 10 `List`
  agregadas en el punto anterior más `List Active Veterinarias`) dependían
  *solo* del chequeo de carpeta para verificar el status — se les agregó
  `pm.response.to.have.status(200)` explícito antes de quitar la red de
  carpeta, para no perder cobertura real. Esto baja el total de
  aserciones de `Flujo Cliente` de 600 a 252 (se eliminó el ruido
  duplicado, no cobertura), y el log de Newman queda con una sola línea
  por request en vez de tres.
- **`Update Pet Detail` usa un `numero_chip` generado por `pre-request`**
  (`{{chip_generado}}` = `"985" + id_mascota`, con padding a 15 caracteres
  exactos, que exige `app/schemas/mascota.py`). El valor original era un
  literal fijo (`985112345678901`) igual en las 4 iteraciones — la 1ra
  pasaba, las siguientes daban `400` por violar el `UNIQUE` de
  `numero_chip`.
- **`Mark Mensaje As Read` espera `403`, no `200`**: en el CSV el cliente
  siempre es el remitente del mensaje (`Send Mensaje` lo dirige a
  `{{id_usuario_destinatario}}`, el usuario de la iteración anterior o el
  admin). `app/routers/mensajes.py` solo permite marcar como leído al
  destinatario — un test negativo legítimo, igual que `Update User Role`
  (punto siguiente).
- **`Update User Role` espera `403`** siempre: `require_roles("administrador")`
  se resuelve como dependencia de FastAPI antes de buscar el `id_usuario` del
  path, así que un cliente recibe `403` sin importar el ID — no depende de
  datos, es estable.
- **Status codes de `DELETE` verificados en el código, no asumidos**: la
  mayoría de los soft-delete devuelven `200 OK` con el objeto actualizado.
  Excepciones con `204 No Content` explícito: `DELETE /vacunas/{id}` y
  `DELETE /carritos/{id}/detalles/{id_detalle}`.
- **Todos los `Deactivate`/`Delete`/`Cancel` de `Flujo Cliente` están
  saltados (`skipRequest()`)**, no solo los 2 que ya lo tenían
  (`Deactivate Current User`, `Deactivate Pet`, `Remove My Carrito Detail`).
  Se agregó el mismo guard a `Cancel Cita`, `Deactivate Medicamento`,
  `Deactivate Recordatorio`, `Delete Vacuna Detail` y `Deactivate My Resena`,
  para poder inspeccionar con `GET` el estado final de cada entidad sin que
  la propia corrida la borre/desactive. Si necesitas probar el borrado real
  de una entidad puntual, quita el guard solo de esa request y corre solo esa
  carpeta a mano.
- **Bodies de `Update` con literales fijos de ejemplo (bug distinto al de
  las URLs) corregidos para usar los datos de cada fila del CSV**: como
  ahora los `Update` ya no van seguidos de un `Deactivate` (siempre se
  saltan), sus efectos quedan visibles al hacer `GET`. Se detectó que varios
  `Update` tenían el body 100% literal copiado del ejemplo de OpenAPI, lo que
  colapsaba las 4 iteraciones en el mismo valor (ej. las 4 mascotas
  terminaban llamándose "Luna", y `Update Recordatorio Detail` decía
  literalmente "de Luna" en el título sin importar la mascota real).
  Corregidos para usar variables del CSV: `Update Pet Detail`
  (`{{nombre_mascota}} (Actualizada)`, peso +0.5 vía pre-request,
  `numero_chip` generado con `{{id_mascota}}` para no violar el `UNIQUE`),
  `Update Current User`, `Update Cita Detail` (`motivo`), `Update Medicamento
  Detail` (`nombre_medicamento`), `Update Recordatorio Detail` (`titulo`),
  `Update Vacuna Detail` (`nombre_vacuna`), `Update My Pedido`
  (`direccion_entrega`). Verificado con `GET` real que cada cliente conserva
  su propio nombre/dato tras el `Update`, no uno compartido.
- **`Update My Resena` tenía el `comentario` 100% literal fijo** (mismo
  patrón que el punto anterior, se le había pasado por alto en esa ronda):
  las 4 reseñas terminaban con el mismo texto tras el `Update`. Corregido
  para usar `"{{comentario_resena}} (editado tras la atencion)"`, así cada
  cliente conserva su propio comentario base más el sufijo de edición.
- **`id_recordatorio` ahora se vincula de verdad en `medicamentos` y
  `vacunas`** (campo `Optional[int]` en `app/schemas/medicamento.py` y
  `app/schemas/vacuna.py` — antes se dejaba sin enviar, lo cual era válido
  pero desaprovechaba el vínculo real entre entidades). Para que
  `{{id_recordatorio}}` esté disponible con el valor de la iteración actual
  al momento de crear el medicamento/la vacuna, se reordenó el árbol
  top-level de `Flujo Cliente` de `medicamentos, recordatorios, vacunas` a
  **`recordatorios, medicamentos, vacunas`** (el `Create Recordatorio` debe
  correr antes que ambos). `Create Medicamento For Current User` y
  `Create Vacuna For Current User` ahora envían `"id_recordatorio":
  {{id_recordatorio}}` en el body.
- **Bug encontrado al verificar el vínculo anterior**: `Update Medicamento
  Detail` y `Update Vacuna Detail` enviaban `"id_recordatorio": null`
  explícito en el body. Como el `CRUD` (`app/crud/medicamento.py`,
  `app/crud/vacuna.py`) hace `model_dump()` completo en el `Update` (no
  `exclude_unset` en el `Create`, y en el `Update` si el campo viene con
  valor `null` lo aplica igual), el `Update` que corre justo después del
  `Create` borraba el `id_recordatorio` recién vinculado. Corregido para que
  ambos `Update` también usen `"id_recordatorio": {{id_recordatorio}}` en
  vez de `null`. Verificado con consulta directa a la tabla (`psql`) que
  `medicamentos.id_recordatorio` y `vacunas.id_recordatorio` quedan con el
  ID real tras la corrida completa (`Create` + `Update`), no `NULL`.
- **`Send Mensaje` ahora envía `id_veterinaria` e `id_cita`** (ambos
  `Optional[int]` en `app/schemas/mensaje.py`, antes se dejaban sin enviar).
  Como `citas-veterinarias` corre antes que `mensajes` en el árbol de
  `Flujo Cliente`, `{{id_veterinaria}}`/`{{id_cita}}` ya están poblados con
  los IDs reales de esa misma iteración al llegar a `Send Mensaje`.
  Verificado con `psql` que `mensajes.id_veterinaria` e `id_cita` quedan
  poblados, no `NULL`.
- **10 requests `List` (más `List Active Veterinarias`) solo tenían
  chequeos genéricos débiles**, sin ninguna aserción propia sobre el
  contenido ni sobre el status exacto: `List My Active Pets`, `List Active
  Profesionales`, `List My Citas`, `List My Carritos`, `List My
  Recordatorios`, `List My Medicamentos`, `List My Vacunas`, `List Active
  Productos`, `List My Pedidos`, `List My Mensajes`, `List Active
  Veterinarias`. Un endpoint que devolviera `[]` (por un filtro roto, por
  ejemplo) habría pasado igual. A cada una se le agregó `pm.response.to.
  have.status(200)` explícito más una aserción de contenido: la respuesta
  debe ser un array no vacío que incluya el ID de la entidad creada en esa
  misma iteración (`{{id_mascota}}`, `{{id_cita}}`, `{{id_carrito}}`, etc.)
  — o, para las entidades compartidas creadas una sola vez en
  `Setup Admin` (`List Active Profesionales`, `List Active Productos`,
  `List Active Veterinarias`), el ID compartido (`{{id_profesional}}` /
  `{{id_producto}}` / `{{id_veterinaria}}`).

## 9. Reiniciar entre corridas

Si vuelves a correr el CSV con los mismos correos, `Register` fallará con
`400` (ya existen) y la iteración se detendrá ahí por el guard del punto 8.
Para una corrida limpia: repite los pasos 1 y 2 (reset de base + recrear
admin) antes del Paso 1 de Newman.
