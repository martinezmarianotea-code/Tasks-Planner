# Endpoints de Tasks Planner

Consulta rápida sin conectar a servidores ni leer secretos:

```bash
python3 scripts/api-info.py
python3 scripts/api-info.py --group cloud
python3 scripts/api-info.py --group local
```

Contratos OpenAPI 3.1: [nube](cloud.openapi.json) y [servidor local](local.openapi.json). Puedes abrirlos en una herramienta OpenAPI. No contienen tokens, contraseñas o cuentas personales. `python3 scripts/generate-api-reference.py` actualiza las RPC desde las firmas de las migraciones; no modifica la base de datos.

## Servicios y autenticación

| Servicio | Base | Credenciales del cliente |
| --- | --- | --- |
| Web pública | `https://tasks-planner-two.vercel.app` | Ninguna para activos; sesión para tu cuenta |
| Auth/REST | `https://istnwjlbodcdjdeslebp.supabase.co` | Cabecera `apikey` pública; `Authorization: Bearer <access_token>` cuando corresponda |
| Servidor SQLite | `http://127.0.0.1:8765` | `Authorization: Bearer <clave-local>` |

Vercel sirve activos; **no aloja `/api/state` ni un backend SQLite**. La vista previa nube del lanzador usa Supabase; `--mode local` usa el servidor privado y datos diferentes. Las claves administrativas solo se usan en herramientas locales y nunca en la interfaz.

## Cuenta

| Método y ruta | Operación | Condiciones |
| --- | --- | --- |
| `POST /auth/v1/signup` | Registro por correo/contraseña | Registro sin confirmación por decisión temporal; no prueba titularidad del correo |
| `POST /auth/v1/token?grant_type=password` | Inicio de sesión | Correo/contraseña |
| `POST /auth/v1/token?grant_type=refresh_token` | Renovar sesión | Refresh token; nunca imprimirlo |
| `GET /auth/v1/user` | Identidad actual | Sesión |
| `PUT /auth/v1/user` | Perfil, contraseña o cambio de correo | Sesión; la UI reautentica para cambios sensibles; correo requiere confirmar ambas direcciones |
| `POST /auth/v1/recover` | Enlace de recuperación | Respuesta neutra; no revela existencia de una cuenta |
| `GET/POST /auth/v1/verify` | Consumir enlace/OTP | Token de un correo; enlaces de un solo uso y duración limitada |
| `POST /auth/v1/logout?scope=local` | Cerrar sesión actual | Sesión; `global` revoca renovaciones de todas las sesiones |

## Datos y RPC

Lectura por titular: `GET /rest/v1/planner_states?select=revision,body&user_id=eq.<UUID>`. No hay acceso a planes ajenos para roles de soporte o administración. Las escrituras directas del cliente están revocadas.

Todas las RPC siguientes usan `POST /rest/v1/rpc/<nombre>` con JSON:

| RPC | Parámetros | Permiso |
| --- | --- | --- |
| `save_planner_state` | `expected_revision`, `new_body` | Titular; validación, tamaño, revisión y mantenimiento |
| `planner_role` | `{}` | Sesión; consulta el rol real en esquema privado |
| `planner_service_status` | `{}` | Estado público sin datos de cuentas |
| `planner_create_ticket` | `ticket_subject`, `ticket_category`, `message_body` | Usuario autenticado; límite por cuenta |
| `planner_reply_ticket` | `request_id`, `message_body` | Titular del ticket o soporte |
| `planner_update_ticket` | `request_id`, `new_status`, `new_priority`, `assign_to_me` | Titular con restricciones o soporte |
| `planner_admin_overview` | `{}` | Admin/owner; métricas agregadas |
| `planner_admin_accounts` | `search_text`, `page_offset` | Admin/owner; metadatos, nunca planes |
| `planner_assign_role` | `target_user`, `new_role` | Admin/owner según rol objetivo; sin autoascenso |
| `planner_set_maintenance` | `enabled`, `public_message` | Admin/owner; no usar para pruebas en producción |
| `planner_admin_audit` | `page_offset` | Admin/owner; sin cuerpos privados |
| `planner_delete_own_account` | `confirmation: "ELIMINAR"` | Titular no propietario; AMR de contraseña reciente comprobado por servidor |

`GET /rest/v1/support_tickets` y `GET /rest/v1/support_messages` aplican RLS de titular/soporte. Filtrar un UUID en la URL no concede acceso. Los tipos, requisitos y valores por defecto están en OpenAPI y SQL.

Ejemplo de guardado con nombres de entorno, sin credenciales reales:

```bash
curl "$SUPABASE_URL/rest/v1/rpc/save_planner_state" \
  -H "apikey: $SUPABASE_PUBLISHABLE_KEY" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H 'Content-Type: application/json' \
  --data-binary @cambio-revisado.json
```

`cambio-revisado.json` contiene `expected_revision` y `new_body`; debe ser una copia revisada del propio usuario. No usar ejemplos de escritura en una cuenta personal como prueba automática. Ante `409`, volver a leer y resolver diferencias; no sobrescribir ciegamente. La app utiliza una cola local por cuenta para cambios pendientes.

## API local

| Método y ruta | Entrada/salida |
| --- | --- |
| `GET /api/state` | `{revision, state}` |
| `POST /api/state` | Entrada `{revision, state}`; devuelve nueva revisión o 409 |
| `GET /api/materials` | Lista de rutas de biblioteca local permitidas |
| `POST /api/material` | `{path}`; contenido del archivo tras validar la ruta |

La clave local se muestra únicamente al arrancar el servidor privado; no es una credencial Supabase. No publicar el servidor en Internet ni añadir SQLite/materiales al build.

## Errores y distribución

`400` entrada inválida; `401` sesión ausente/caducada; `403` permiso insuficiente; `409` revisión concurrente; `413` tamaño; `429` frecuencia; `503` mantenimiento. La app conserva formularios o pendientes cuando no puede guardar. Las respuestas reales pueden incluir códigos adicionales de Supabase; no registrar cuerpos con credenciales.

El único almacenamiento público de producto es `GET /storage/v1/object/public/app-releases/<archivo.apk>`. El nombre contiene el hash; `web/release.json` identifica versión/checksum. No contiene documentos ni datos de cuentas.

Fuentes de diseño: [Data API de Supabase](https://supabase.com/docs/guides/api), [permisos y RLS](https://supabase.com/docs/guides/api/securing-your-api), [cuentas y contraseñas](https://supabase.com/docs/guides/auth/passwords).
