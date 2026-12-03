# 004 · Permisos, privacidad y ciclo de vida de cuentas - Plan

## Triage

- **Tamaño:** grande - cruza `security`, `usuarios`, `productos`, `gestores_veterinaria`, `mensajes`, `veterinarias`, `pedidos`, `citas_veterinarias` y el servicio de catálogo del gestor en Angular.
- **Tests:** suite completa (`pytest` + `ng test --watch=false` + `ng build`) - impacta contratos de autorización en múltiples módulos.

## Enfoque

Separar DTO público vs de gestión en productos sin tocar el modelo DB, reutilizar validadores existentes de `app/schemas/validadores.py` en `usuario.py`, y concentrar la verificación de ficha+clínica activa en helpers compartidos en `pedidos.py` y `citas_veterinarias.py`.

## Implementación

1. **Productos (`pet-care-backend/app/schemas/producto.py`, `app/routers/productos.py`, `pet-care-frontend/src/app/features/gestor/catalogo/catalogo.service.ts`):**
   - Dividir `ProductoPublicoResponse` (sin `precio_compra`) y `ProductoResponse` (con `precio_compra`, solo para `gestor`).
   - Agregar `GET /productos/mi-veterinaria` restringido a `gestor` (devuelve `list[ProductoResponse]` ya filtrado por `ficha.id_veterinaria`).
   - Actualizar `CatalogoService.listar()` en Angular para consumir `/productos/mi-veterinaria` y quitar `precio_compra` de `tienda.models.ts`.
2. **Gestores y mensajes (`pet-care-backend/app/routers/gestores_veterinaria.py`, `app/routers/mensajes.py`, `app/schemas/mensaje.py`):**
   - Proteger `GET /gestores-veterinaria`, `/veterinaria/{id}` y `/{id}` con `require_roles("administrador")`.
   - Hacer `id_cita: int` obligatorio en `MensajeCreate` (si no hay otro caso de uso real en frontend; verificar tests existentes).
3. **Usuarios, roles y soft-delete (`pet-care-backend/app/crud/usuario.py`, `app/routers/usuarios.py`, `app/schemas/usuario.py`):**
   - En `cambiar_activo_usuario` y `desactivar_usuario`: sincronizar `Profesional` y `GestorVeterinaria`.
   - En `DELETE /usuarios/me`: bloquear si `usuario_actual.rol == "administrador"` y `contar_usuarios_activos_con_rol(db, "administrador") <= 1`.
   - En `PATCH /usuarios/{id}/rol`: bloquear con `400` si el usuario tiene ficha activa en `Profesional` o `GestorVeterinaria`.
   - Aplicar `validar_contrasena_inicial`, `validar_y_formatear_nombre_completo` y `validar_telefono_opcional` en `UsuarioCreate`/`UsuarioUpdate`.
   - Limpiar import duplicado en `app/routers/usuarios.py:25`.
4. **Verificación de personal y clínica activa (`pet-care-backend/app/routers/pedidos.py`, `app/routers/citas_veterinarias.py`):**
   - Validar `profesional.activo` y `veterinaria.activo` en `list_pedidos_mi_veterinaria`, `update_pedido_estado`, `get_cita_del_profesional`, `update_cita_estado` y `list_citas_clinica`.
5. **Veterinarias y seguridad (`pet-care-backend/app/schemas/veterinaria.py`, `app/core/security.py`):**
   - Quitar `calificacion_promedio` de `VeterinariaCreate` y `VeterinariaUpdate` (mantenerlo solo en `VeterinariaResponse`).
   - En `security.py:85`, envolver `int(id_usuario_str)` en `try/except (ValueError, TypeError)` -> `credentials_exception` y eliminar imports duplicados en líneas 1-5.
6. **Tests:**
   - Actualizar/añadir pruebas en `test_productos.py`, `test_gestores_veterinaria.py`, `test_mensajes.py`, `test_mensajes_cita.py`, `test_admin_usuarios.py`, `test_usuarios_rol.py`, `test_veterinaria_inactiva.py`, `test_veterinarias.py`, `catalogo.service.spec.ts` y `tienda.spec.ts`.

## Decisiones

- **Nuevo endpoint `GET /productos/mi-veterinaria` para el gestor** - evita filtrar el catálogo global en el cliente (`catalogo.ts:52`) y garantiza que `precio_compra` nunca salga por `GET /productos`.
- **Exigir `id_cita` en `POST /mensajes`** - en PeludOS todo chat ocurre alrededor de una cita (`Chat` componente). Si en el futuro se quiere mensajería por pedido, se añadirá `id_pedido` con validación de pertenencia explícita.

## Riesgos y mitigación

- **Tests antiguos que registran usuarios con contraseñas cortas (<8 chars) o mensajes sin `id_cita`:** revisar `tests/test_mensajes.py` y helpers de registro en `tests/` para actualizar los casos intencionales y agregar pruebas negativas para los rechazos nuevos.
