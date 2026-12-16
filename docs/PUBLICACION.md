# Preparación para distribución pública

## Aplicación y código son decisiones distintas

Abrir el registro no publica los planes. Los usuarios comparten el producto, no las filas de datos. Publicar el código en GitHub tampoco exige hacer públicas las credenciales o datos operativos.

El código fuente es público desde el 16 de diciembre de 2026 bajo licencia MIT. Se publicó con un historial nuevo, sin notas de contexto ni datos personales; las credenciales y datos operativos siguen fuera del repositorio.

## Contenido de producto

El arranque está vacío por cuenta; la documentación de uso y las páginas públicas son generales. Los documentos originales de contexto se conservaron localmente en un directorio ignorado. No se distribuyen por el build ni por la exportación de fuente. Esto no elimina automáticamente esos contenidos de commits históricos.

`python3 scripts/export-public-source.py` genera `exports/Tasks-Planner-source.zip` desde una lista permitida del árbol actual, sin `.git`, `.env`, datos, claves, APK de desarrollo ni notas de contexto. Se revisan patrones de secretos antes de generarlo. Es un snapshot para revisión, no un cambio de visibilidad ni una reescritura del historial.

Las licencias de las tipografías permanecen incluidas.

## Android

El APK release tiene una firma privada estable y se ofrece con checksum desde Acerca de. No se afirma publicación en Google Play. Validar instalación, actualización, permisos, avisos, reinicio, ahorro de batería, selector de archivos y accesibilidad en hardware antes de anunciar soporte general de dispositivos.

## Bloqueos para un lanzamiento comercial

1. Asignar la cuenta propietaria explícita y disponer de operadores reales de soporte.
2. Completar identidad/contacto público del responsable y textos legales revisados para el contexto de distribución.
3. Mantener el canal de recuperación por correo, configurado y probado con fixtures propios. La verificación de registro permanece desactivada por instrucción temporal; no se anuncia titularidad verificada del correo.
4. Validar físicamente el APK y custodiar/resguardar la firma privada.
5. Definir retención y limpieza de auditoría, incidentes, respaldos y recuperación operativa.
6. Medir cuotas y carga antes de invitar usuarios; no contratar planes automáticamente.

La entrega incorpora herramientas técnicas para operación; no equivale a certificación de seguridad, cumplimiento legal o garantía de disponibilidad.
