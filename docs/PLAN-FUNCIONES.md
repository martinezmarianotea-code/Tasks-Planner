# Evolución funcional de Tasks Planner

Actualizado: 31 de octubre de 2026. Prioridad: utilidad cotidiana, privacidad por cuenta y funciones verificables, sin IA y sin contratar servicios.

## Entrega de calendario y organización

Implementado para esta entrega:

1. Calendario mensual de seis semanas, semana y agenda de 30 días.
2. Navegación por periodos, selección de día y salto a un mes.
3. Creación, edición y duplicación de eventos.
4. Eventos con horario, de todo el día y de varios días.
5. Repetición diaria, laboral, semanal, quincenal, mensual y anual.
6. Fin de una serie y omisión de una fecha concreta.
7. Archivo y restauración de eventos.
8. Lugar, enlace, notas y asociación a proyecto.
9. Avisos de superposición entre eventos y citas fijas.
10. Reserva de los horarios en la agenda automática.
11. Fechas límite de tareas en el calendario.
12. Próximos compromisos en Mi día.
13. Avisos previos configurables por evento.
14. Recordatorio explícito con fecha y hora por tarea.
15. Centro de avisos con pendientes y próximos.
16. Posposición de diez minutos y marcado como atendido.
17. Deduplificación de avisos web por cuenta y coordinación entre pestañas compatibles.
18. Programación local Android para avisos con la app cerrada, hasta 35 días y 500 avisos.
19. Restauración de la programación Android al reiniciar y cancelación al cerrar sesión.
20. Exportación ICS con recurrencias, excepciones y alarmas.
21. Exportación de archivos y selección de copias JSON desde Android.
22. Filtros de tareas por proyecto, vencidas, pendientes, completadas y archivadas.
23. Orden por prioridad, fecha límite, duración y nombre.
24. Duplicación, archivo y restauración de tareas.
25. Notas de tareas y búsqueda ampliada.
26. Notas personales con fijación, archivo y restauración.
27. Biblioteca de enlaces reales de las tareas y eventos.
28. Resumen semanal de enfoque y tareas completadas.
29. Exportación JSON versionada y restauración con validación y vista previa.
30. Atajos de teclado para tareas, eventos y búsqueda.
31. Inicio neutral para nuevas cuentas y lectura compatible de los datos anteriores.
32. Protección frente a respuestas retrasadas de otra sesión y cierre de sesión entre pestañas.

La validación incluye pruebas unitarias, navegador con datos sintéticos, build web y compilación Android. La entrega física de avisos Android, reinicio, selección de archivos y batería necesitan pruebas en hardware; compilar no prueba esa entrega. Los avisos web requieren la app abierta. ICS no es sincronización automática.

## Entrega de operación multiusuario (0.4.0)

Implementado y verificado:

- Perfil por cuenta, cambio de contraseña con contraseña actual y gestión de sesiones.
- Eliminación de cuenta con autenticación reciente comprobada en servidor y cascada de sus datos.
- Solicitudes de soporte, conversación, categoría, estado, prioridad y asignación.
- Roles usuario/soporte/administrador/propietario en un esquema privado, sin confiar en metadatos editables.
- Directorio de cuentas, métricas agregadas y auditoría para roles autorizados; sin vista de planes ajenos.
- Mantenimiento en modo consulta aplicado por la RPC de guardado, con banner de estado.
- Escrituras directas del cliente a la tabla de planes revocadas; validación y control de revisión en la RPC.
- Ayuda, información de privacidad y páginas públicas sin contexto personal.
- APK 0.4.0 firmado para distribución, descarga pública específica y checksum; edición de desarrollo conservada.
- Build con lista permitida, protección frente a secretos/symlinks y limpieza de artefactos anteriores.
- CI sin credenciales de producción, pruebas SQL temporales y exportación limpia de fuente sin historial privado.

La cuenta propietaria real requiere un correo indicado explícitamente. El repositorio sigue privado hasta aclarar si se quiere publicar también el código. La identidad/contacto público del responsable, validación física Android, política de retención y revisión legal siguen pendientes para un lanzamiento comercial.

## Entrega de mejoras del 31 de octubre

Implementado:

- Borradores locales por cuenta de tareas, eventos y notas; recuperación explícita, siete días de retención, máximo veinte y limpieza al salir/cambiar de identidad.
- Edición de una ocurrencia mediante un evento separado y una exclusión guardados atómicamente; se puede reprogramar sin cambiar la serie.
- Zonas IANA fijas por evento, visualización en la zona del dispositivo, recurrencias durante DST y VTIMEZONE en ICS para 1900–2100.
- Reprogramación por arrastre en mes/semana con formulario de revisión y alternativa accesible por fecha; las series separan solo esa ocurrencia.
- Año y disponibilidad de siete días; horarios generales o por día, días de descanso y pausa diaria.
- Márgenes de traslado antes/después; conflictos y agenda consideran estos intervalos.
- Hasta treinta plantillas privadas de eventos.
- Hasta cinco avisos por evento, silencio y posposición configurable; compatibles con la programación Android existente.
- Importación ICS con vista previa, UID estable, duplicados y advertencias explícitas para reglas no admitidas; límite de 1 MB/5000 eventos.
- Selección múltiple de tareas, archivo/restauración, prioridad/proyecto y deshacer protegido frente a cambios posteriores.
- Etiquetas, hasta veinte vistas guardadas, dependencias sin ciclos y explicación de bloqueos.
- Revisión semanal escrita por el usuario, comparación de estimación/tiempo real y objetivo diario opcional.
- Renombrado y archivo/restauración de proyectos sin perder referencias; búsqueda global.
- Herramienta local de configuración SMTP con verificación TLS, sin credenciales en el build.
- Disparadores automáticos de GitHub Actions desactivados por instrucción del usuario; se mantienen verificaciones locales.

## Cierre de recuperación, edición sin conexión y organización (0.5.0)

- Recuperación real y cambio de correo con confirmación en ambas direcciones verificados con una cuenta temporal y alias únicos. Limpieza de mensajes limitada a esos alias; sin leer cuerpos personales.
- Cambio de correo disponible en Mi cuenta con contraseña actual, aviso de confirmaciones y datos conservados.
- Cola durable por cuenta, recarga completamente sin red, combinación de cambios independientes y resolución explícita de diferencias con revisión de servidor. Protección de pestañas atrasadas y salida con copia antes de descartar.
- Copia de la configuración pública en la aplicación instalada para permitir el arranque sin red. Identidad estable de registros de enfoque para evitar doble conteo al combinar.
- Endpoints documentados en OpenAPI y CLI; arquitectura y verificación publicadas en documentación de desarrollo.
- APK y auxiliares organizados en `artifacts/android/`; scripts alineados y versión Android centralizada. Selector Android compatible con archivos de calendario, sin cambiar el certificado release.
- Lanzador de terminal dentro del proyecto, con vista previa nube, modo privado y acceso a endpoints.
- Etiquetas y errores del producto en lenguaje cotidiano; formatos de archivo conservados y detalles técnicos separados de las pantallas de uso.

## Pendientes que requieren otra dependencia o una entrega específica

| Función | Dependencia o alcance restante |
| --- | --- |
| Cuenta propietaria | La dirección indicada debe registrarse primero; no existe una cuenta coincidente en la última comprobación. No crear contraseñas personales ni asignar otro correo automáticamente. |
| Android físico y respaldo de firma | Dispositivo real y destino privado de respaldo; no se puede sustituir por compilación. |
| Web Push con página cerrada | Servicio de entrega, claves y operación dentro de cuotas gratuitas. |
| Google/Outlook | Credenciales OAuth, permisos mínimos y conciliación; importar ICS no equivale a sincronización. |
| Adjuntos privados | Storage con RLS, cuotas y permiso específico para materiales; no subir documentos personales automáticamente. |
| Colaboración | Modelo explícito de compartición; no relajar aislamiento por defecto. |
| Lanzamiento comercial | Identidad/contacto público, retención de auditoría y revisión legal. |

Las pruebas de navegador usan datos sintéticos. Las pruebas de integración crean y limpian cuentas propias. No se contratan servicios ni se cambian planes. Las funciones pendientes no se anuncian como disponibles.
