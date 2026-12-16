# Verificación de la entrega 0.5.0

31 de octubre de 2026. Evidencia de pruebas, no certificación ni promesa de ausencia de fallos. No se usan cuentas personales o bases SQLite personales como fixtures. El punto de control registra el commit y despliegue final.

## Comando repetible

```bash
python3 scripts/check.py --browser --sql
```

Aprobado: 53 pruebas de reglas/seguridad del build, sintaxis de todos los módulos, build con URL y clave pública reales, API local en un directorio temporal, materiales sintéticos, lanzador, nueve pruebas de navegador y PostgreSQL temporal.

| Flujo | Evidencia |
| --- | --- |
| Registro, login y recuperación visible | `auth_ui_check.py`: cuatro anchos, validación y errores |
| Perfil, contraseña y cambio de correo | `operations_ui_check.py`: contraseña incorrecta/correcta, confirmaciones y datos pendientes |
| Recuperación real | `smtp_recovery_check.py`: recepción en alias único, enlace real, contraseña nueva y login; fixtures retirados |
| Cambio de correo real | Misma prueba: confirmación en ambas direcciones y login con dirección nueva; sin consultar mensajes personales |
| Sesiones e identidad | `session_ui_check.py`: respuesta atrasada A/B, salida entre pestañas y logout y borrado de cuenta atrasados que no cierran una sesión nueva |
| Edición de tareas y organización | `planning_tools_ui_check.py`: borradores, etiquetas, dependencias/ciclos, filtros, acciones múltiples y deshacer |
| Calendario | `calendar_ui_check.py`: recurrencias, excepciones, superposiciones, archivo/restauración, alarmas y copias |
| Una ocurrencia y arrastre | `planning_tools_ui_check.py`: formulario preparado y cancelación sin modificar la serie, separación atómica |
| Zonas y medianoche | Pruebas de reglas: DST, fechas al viajar, primer instante ambiguo y fin exclusivo al llegar a medianoche |
| Sin conexión y recarga | `offline_ui_check.py`: cola durable con sesión caducada, pestaña atrasada y copia antes de descartar y funcionamiento online con almacenamiento local bloqueado |
| Reconciliación | Cambios independientes conservados, elección explícita y rechazo de una resolución basada en nube antigua |
| Aplicación completamente desconectada | `pwa_offline_check.py`: caché real de configuración/módulos, recarga sin red, edición durable y posterior sincronización |
| Copias y calendarios | Vista previa, tamaños, datos inválidos, excepciones no admitidas, identificadores estables y duplicados |
| Ayuda y lenguaje | Botones sin formatos técnicos, errores comprensibles, ciudades por nombre y diferencias sin estructuras internas |
| Diseño | `responsive_check.py`, `appearance_check.py`: diez anchos, temas, paletas, contraste principal y persistencia |
| Soporte/administración/borrado | UI simulada y `operations_sql_check.py`: permisos, aislamiento, mantenimiento y autenticación reciente |
| API local | `local_api_check.py`: autorización, revisión/conflicto, persistencia, entradas inválidas, rutas y symlinks |
| Lanzador | Archivo validado con `desktop-file-validate`, permiso de ejecución, confianza local y arranque real de vista previa |
| Android | Release/desarrollo compilados; selector para copias/calendarios; certificado release conservado frente al anterior |
| Distribución | APK público con ruta ligada al hash; `distribution_check.py` compara bytes, checksum y firma |

## Correcciones relevantes

- Barra móvil en una sola fila tras incorporar la búsqueda; evita una segunda fila que tapaba contenido.
- Importación ausente en la acción de omitir fechas y separar ocurrencias.
- Comprobación de ocurrencias por su fecha de origen, aunque aparezcan en otro día del dispositivo.
- Cambio de sesión durante un logout o borrado retrasado: la sesión nueva no se borra.
- Guardado local bloqueado por el navegador: permite seguir usando la nube, conserva el formulario al fallar un guardado sin red y no impide cerrar sesión.
- Cola compartida entre pestañas: una copia atrasada no puede sobrescribir cambios más recientes.
- Revisión de nube repetida antes de aceptar diferencias, sin sobrescritura ciega.
- Arranque sin red: configuración pública en caché y recuperación local incluso con sesión pendiente de renovar.
- Evitar duplicación del tiempo del mismo temporizador al combinar registros.
- Selector Android: antes solo admitía copias; ahora permite archivos de calendario y rechaza rutas de archivo no válidas.
- Coherencia de textos: retirada de estados antiguos que indicaban correo o edición sin conexión no disponibles.

## Rendimiento observado

Con 5000 series sintéticas, una representación mensual en Node pasó de aproximadamente 2 segundos a 0,7 segundos al expandir e indexar una sola ventana en vez de repetir el cálculo por cada celda. Es una medición local orientativa, no un objetivo garantizado en teléfonos o una prueba de carga del servidor.

## Límites comprobables

No hay teléfono ni emulador instalado en este entorno. La compilación/firma no prueban entrega física de avisos, reinicio, bloqueo, batería o selección de archivos en un dispositivo. No hay publicación en Google Play.

La cuenta candidata a propietaria todavía no está registrada en la última comprobación. No se asignaron permisos a otra cuenta ni se crearon contraseñas personales. El registro normal y el uso del planificador están disponibles.

No están activados Web Push con la página cerrada, OAuth Google/Outlook, adjuntos privados o colaboración. Requieren credenciales/modelos de permisos adicionales; no se anuncian como funciones disponibles. No se modificaron planes ni presupuestos, no se ejecutó GitHub Actions ni se publicó el repositorio.


## Publicación comprobada

Código funcional final: `e4cab6c`. Vercel `dpl_GnWPJUYAtuTdDViRMFN1Emum2yYL`, READY. Activos públicos contrastados con los archivos locales. Prueba real posterior de login, aislamiento, guardado, conflicto, tareas/eventos/notas y dos sesiones: aprobada; fixtures retirados.

Recuperación y cambio de correo desde la interfaz publicada 0.5.0: aprobados con alias propios y limpieza de cuenta/mensajes. Distribución Android 0.5.0: bytes, hash y firma comprobados. Hash release: `f5c70da0d50899b969c0a9b5ec5bec4dfa5c3912b4a543f5d23532eb31895e57`. No hay verificación física de teléfono.
