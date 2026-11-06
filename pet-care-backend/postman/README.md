# Postman / Newman — PeludOS

Coleccion de humo para la API. Dos carpetas:

- **Smoke cliente (DB vacia)**: registro, login, perfil, mascota, recordatorio, citas, carritos y mensajes. Corre contra una base recien creada (idempotente: si el correo ya existe, el registro acepta 400 y el login sigue funcionando).
- **Flujo admin y tienda (requiere admin promovido)**: login admin, listado de usuarios, veterinaria, producto, carrito y pedido. Necesita un usuario con rol `administrador`.

## Preparacion

```bash
cd pet-care-backend
docker compose up -d            # db + api en localhost:8000
```

## Promover un usuario a administrador

El registro publico crea clientes. Para probar los endpoints de admin, promové con SQL (fuera de Postman):

```bash
docker compose exec -T db psql -U peludos_user -d peludos_db \
  -c "UPDATE usuarios SET rol='administrador' WHERE correo_electronico='cliente.postman@example.com';"
```

Luego en `postman/environment.local.json` poné ese mismo correo en `correoAdmin` (en entorno local, la contrasena ya es `Secreta123`; en Postman UI cambiala por la tuya).

## Correr la colección

Con Postman UI: importa `postman/peludos.postman_collection.json` y `postman/environment.local.json`.

Como humo automatico con [Newman](https://www.npmjs.com/package/newman):

```bash
cd pet-care-backend

# carpeta segura contra DB vacia (la usa el CI)
newman run postman/peludos.postman_collection.json \
  -e postman/environment.local.json \
  --folder "Smoke cliente (DB vacia)"

# requiere admin promovido (ver arriba)
newman run postman/peludos.postman_collection.json \
  -e postman/environment.local.json \
  --folder "Flujo admin y tienda (requiere admin promovido)"
```

## Detalles de la coleccion

- Las variables de ids (`idMascota`, `idCarrito`, etc.) viven a nivel de coleccion y se capturan con scripts `test` entre requests, dentro de la misma corrida de newman, asi que el env compartido no tiene conflictos.
- La contrasena vacia nunca viaja fuera de `environment.local.json`; no comitear cambios con contrasenas reales.
- CI (`.github/workflows/backend-tests.yml`) corre tanto pytest como la carpeta "Smoke cliente".
