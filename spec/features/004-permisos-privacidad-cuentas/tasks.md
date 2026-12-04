# 004 · Permisos, privacidad y ciclo de vida de cuentas - Tareas

- [ ] Crear rama `fix-permisos-privacidad-cuentas` desde `origin/main`.
- [ ] Separar `ProductoPublicoResponse` (sin `precio_compra`), agregar `GET /productos/mi-veterinaria` para `gestor` y actualizar `catalogo.service.ts` + `tienda.models.ts`.
- [ ] Restringir listados y detalle de `gestores_veterinaria.py` a `administrador`.
- [ ] Exigir `id_cita` en `MensajeCreate` y validar en `mensajes.py`.
- [ ] Sincronizar `GestorVeterinaria` en `cambiar_activo_usuario` / `desactivar_usuario`, añadir guardia de último admin en `DELETE /usuarios/me` y bloquear cambio manual de rol con ficha activa.
- [ ] Validar `activo` de profesional, gestor y veterinaria en `pedidos.py` y `citas_veterinarias.py`.
- [ ] Aplicar validadores de contraseña y longitud en `UsuarioCreate`/`UsuarioUpdate`, quitar `calificacion_promedio` de `VeterinariaCreate`/`VeterinariaUpdate` y endurecer `security.py`.
- [ ] Actualizar y añadir tests backend y frontend (`pytest`, `ng test --watch=false`, `ng build`).
- [ ] Validar criterios de aceptación, actualizar `spec/constitution/roadmap.md` y abrir PR.
