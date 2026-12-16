# Operación de Tasks Planner

## Roles y alcance

| Rol | Capacidades | No concede |
| --- | --- | --- |
| Usuario | Su plan, perfil, contraseña, sesiones, copias y solicitudes | Leer datos de otra cuenta o cambiar roles |
| Soporte | Su plan y la cola de solicitudes, respuestas, seguimiento y asignación | Directorio de cuentas, roles, mantenimiento o planes ajenos |
| Administrador | Soporte, métricas agregadas, directorio, mantenimiento y auditoría; asignar usuario/soporte | Acceder a planes ajenos, crear propietarios o modificar otros administradores |
| Propietario | Administración y asignación de administradores | Lectura de planes ajenos desde la aplicación o degradarse a sí mismo |

El acceso se decide en PostgreSQL con `planner_private.account_roles`, nunca por un valor editable de `user_metadata`. Los primeros registros siempre son usuarios. La clave administrativa se usa exclusivamente en herramientas locales y no se envía al navegador o a Vercel.

## Primer propietario

La cuenta debe existir. Ejecutar `python3 scripts/bootstrap-owner.py --email owner@example.com` desde una estación autorizada. La operación verifica proyecto/organización, exige un único correo coincidente, bloquea carreras, se niega si ya existe un propietario y añade auditoría. No lee el contenido del plan. No ejecutar sobre una dirección elegida por conveniencia o sobre una cuenta de prueba para habilitar administración real.

La transferencia o incorporación de propietarios adicionales requiere un procedimiento explícito fuera de la UI. No eliminar el último propietario ni usar el registro público para obtener ese rol.

## Soporte

Las solicitudes tienen categoría, estado, prioridad y conversación. Un usuario puede abrir y leer las propias, responder y cerrar/reabrir. Soporte puede leer la cola, responder y gestionar seguimiento. El planificador no se adjunta automáticamente. Límites: tres solicitudes nuevas por hora por cuenta y diez respuestas por minuto. No registrar contraseñas, tokens ni cuerpos de planes en auditoría.

El servicio no tiene aún un equipo con cobertura, tiempo de respuesta garantizado ni notificaciones por correo de soporte. El usuario consulta las respuestas dentro de la app. Sin un propietario asignado no hay un operador habilitado para atender la cola.

## Mantenimiento

Administración → Mantenimiento activa un modo de consulta y un mensaje público. La RPC de guardado devuelve HTTP 503 para usuarios y soporte, manteniendo sus lecturas y el canal de soporte. Administradores/propietarios pueden guardar su propio plan; no obtienen acceso a otros.

No usar esta función para pruebas en producción. Las pruebas de activación/desactivación se ejecutan en PostgreSQL temporal. Las pruebas reales solo comprueban que una cuenta sin permiso no puede activarla.

Antes de un cambio: revisar el diff y compatibilidad, ejecutar pruebas, comprobar el proyecto, aplicar migraciones pendientes y verificar su historial. Desplegar solo el build público. Después: verificar autenticación y flujos con usuarios temporales propios, revisar estado de Vercel y retirar los fixtures. No revertir automáticamente SQL con borrados si falla una parte del despliegue; preparar una corrección compatible.

## Auditoría

Se registran asignaciones de rol, cambios de mantenimiento, respuestas/estados de soporte y eliminación de cuenta. Solo administración/propietario leen el registro por RPC; los clientes no pueden insertarlo, modificarlo ni borrarlo directamente. No contiene cuerpos de mensajes, contraseñas o contenido de planes. Puede conservar UUID de cuentas eliminadas; la identidad del actor se anula cuando se elimina esa cuenta.

No hay todavía purga automática ni retención legal acordada. Definir esa política antes de un lanzamiento comercial. Las pruebas reales eliminan únicamente la auditoría de sus identificadores temporales mediante herramientas locales.

## Eliminación de cuenta

El usuario vuelve a introducir su contraseña y escribe ELIMINAR. El servidor comprueba una autenticación de contraseña reciente (AMR de diez minutos), rechaza a propietarios y elimina únicamente `auth.uid()`. Las relaciones borran plan, rol y solicitudes del titular; mensajes en solicitudes ajenas conservan el texto enviado a soporte y anulan el autor si corresponde. Un token anterior no puede recrear el plan ni abrir soporte tras eliminar el usuario. No se garantiza borrado inmediato de respaldos internos de proveedores.

## Artefactos Android

La versión release usa una firma privada, guardada únicamente en `.env`; nunca regenerarla para resolver un fallo de build. Los APK antiguos de desarrollo no comparten esa firma. La distribución se hace en `app-releases`, un bucket público limitado a APK, sin políticas de escritura para usuarios. No almacenar archivos personales allí.

Los controles nativos validan el origen HTTPS de producción y limitan acciones y tamaño. La página web se actualiza al desplegar; los cambios de contenedor requieren instalar el APK correspondiente.

## Comprobaciones

- `python3 tests/operations_sql_check.py`: migraciones y permisos en PostgreSQL temporal.
- `python3 tests/operations_ui_check.py`: perfil, contraseña, soporte, roles, mantenimiento y eliminación con identidades simuladas.
- `python3 tests/operations_api_check.py`: integración real con cuatro usuarios propios; no consulta planes personales ni activa mantenimiento global.
- `python3 tests/supabase_check.py`: persistencia, RLS y flujos publicados con dos usuarios propios.

Las funciones de operación están acotadas a este proyecto. No son un panel SQL genérico ni permiten ejecutar comandos arbitrarios.

## SMTP de Gmail

La configuración se hace únicamente en Supabase Auth mediante `python3 scripts/configure-smtp.py apply --user remitente@gmail.com`, después de confirmar qué cuenta generó la contraseña de aplicación. La contraseña se lee de `SMTP_PASSWORD` en `.env` (600). `SMTP_USER` se conserva allí después de configurar. No añadir estos valores a Vercel, al código, al build o al navegador.

La herramienta verifica proyecto/organización, autentica contra Gmail mediante STARTTLS sin enviar mensajes, aplica exclusivamente los campos SMTP y relee la configuración. Conserva la política de registro sin confirmación. `status` informa solo indicadores y `verify` comprueba autenticación sin enviar mensajes. La autenticación SMTP no demuestra recepción en una bandeja de entrada: verificar el flujo completo con una cuenta de prueba propia antes de afirmar entrega fiable. No aumentar cuotas ni contratar servicios automáticamente.

## Verificaciones locales y GitHub Actions

Por instrucción del usuario del 31 de octubre, se retiraron los disparadores automáticos de GitHub Actions. El workflow queda únicamente manual; no ejecutarlo como parte de las entregas. El fallo histórico de arranque no se sigue investigando. Mantener `npm test`, sintaxis, build público y pruebas locales pertinentes. `tests/planning_tools_ui_check.py` cubre las nuevas herramientas con datos sintéticos.


## Verificación completa y desarrollo

`python3 scripts/check.py --browser --sql` ejecuta verificaciones locales con datos sintéticos, build con variables públicas, servidor SQLite en una copia temporal, navegador y PostgreSQL temporal. No ejecuta pruebas de producción ni cambia cuentas reales. Los endpoints se listan con `python3 scripts/api-info.py`; sus contratos están en `docs/api/`.

`tests/smtp_recovery_check.py` es una prueba real y explícita: verifica el proyecto, crea una cuenta Auth temporal y usa dos alias únicos de la cuenta SMTP. Consulta por IMAP solo mensajes dirigidos a esos alias, consume los enlaces en navegador y elimina la cuenta y esos mensajes mediante sus UID concretos, sin una purga global del buzón. Nunca imprimir enlaces, contraseñas o direcciones del remitente. La prueba pasó para recuperación y confirmación de cambio de correo.

Los APK están en `artifacts/android/release/` y `artifacts/android/debug/`. `android/version.json` es la referencia de versión/código. Los scripts de build, publicación y distribución usan esas rutas. La firma privada sigue únicamente en `.env`.

La cola de la app conserva cambios ya guardados localmente, separados de los borradores de formulario. No se debe vaciar manualmente para resolver una incidencia: descargar primero una copia o resolver con la nube. La salida explícita ofrece exportación antes del descarte. Soporte/cuenta y las integraciones externas requieren conexión.
