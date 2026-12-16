# Usar Tasks Planner

## Tu cuenta y tus dispositivos

Abre https://tasks-planner-two.vercel.app/ o instala el APK publicado desde Acerca de. Usa la misma cuenta en ambos para sincronizar tu espacio. Cada registro nuevo empieza vacío con un proyecto Personal. El APK ejecuta una WebView en el teléfono y se conecta a la nube; no necesita que una computadora permanezca encendida.

## Organizar el día

1. Define disponibilidad, enfoque, descansos y sueño en Ajustes.
2. Crea proyectos para separar responsabilidades.
3. Añade tareas con duración, prioridad, fechas, notas, subtareas y recordatorios.
4. Reserva citas en Calendario. Las que bloquean horario dejan ese espacio fuera de las tareas flexibles.
5. Usa Comenzar, Pausar y Completar para registrar actividad. El tiempo de sueño es una estimación a partir de tus botones.

Calendario ofrece mes, semana y agenda, eventos de varios días y recurrencias. Editar una serie cambia toda la serie; puedes omitir un día. Archivar conserva elementos para restaurarlos después.

## Recordatorios

La campana reúne avisos pendientes y próximos. Puedes posponer diez minutos o marcar como atendido. En web necesitas dejar la aplicación abierta y permitir notificaciones. Android programa hasta 500 avisos de los próximos 35 días; abrir la app actualiza cambios de otros dispositivos. Los permisos y las restricciones de batería pueden retrasar la entrega. Las alarmas físicas siguen requiriendo validación en tu teléfono.

El despertador nativo es independiente de las tareas y del registro de sueño. Su confirmación todavía no actualiza automáticamente el registro web.

## Mi cuenta, soporte y privacidad

El menú de cuenta permite cambiar el nombre o alias y la contraseña, exportar datos y gestionar sesiones. Para eliminar la cuenta debes introducir la contraseña y escribir ELIMINAR. Las cuentas propietarias deben transferir su rol antes de eliminarse.

Ayuda y soporte permite abrir una solicitud y continuar la conversación dentro de la app. No adjunta tu plan automáticamente. No escribas contraseñas ni claves. La mesa de soporte y la administración solo aparecen con permisos asignados por el servidor.

## Copias y conexión

Exporta JSON antes de restaurar otro archivo. La restauración muestra un resumen y sustituye tu plan actual; no recupera temporizadores activos ni avisos atendidos. Los archivos descargados siguen bajo tu control.

Después de abrir tu cuenta con conexión al menos una vez, puedes guardar cambios sin red. Permanecen en ese dispositivo y se suben al recuperar la conexión. Si otro dispositivo cambió el mismo dato, se muestran ambas versiones para que elijas. Los formularios de tareas, eventos y notas también permiten recuperar borradores tras recargar. Durante mantenimiento puedes consultar tu plan y usar soporte, pero no guardar cambios del plan.

La exportación ICS lleva eventos y alarmas a otro calendario; no crea sincronización bidireccional.

## Android: desarrollo y distribución

La versión release se firma con una clave privada distinta de las instalaciones antiguas de desarrollo. Si Android no permite actualizar una de esas instalaciones, exporta una copia, comprueba que tu información está sincronizada y reinstala la edición release. Desinstalar elimina datos locales del teléfono; no elimina la cuenta de la nube.

No se anuncia publicación en Google Play. La descarga oficial de esta instancia aparece en Acerca de cuando se ha publicado un APK release.

## Modo local de desarrollo

`python3 server.py` inicia un servidor privado en localhost con SQLite y clave de vinculación. Es independiente de las cuentas Supabase. No lo expongas como servicio público. Los archivos opcionales de `materiales/` solo se enumeran tras autenticar la clave local; nunca se incluyen en el build público.

Más información: [ayuda](https://tasks-planner-two.vercel.app/help.html) y [funcionamiento de los datos](https://tasks-planner-two.vercel.app/privacy.html).

## Mejoras de planificación — 31 de octubre

- **Buscar** encuentra tareas, eventos, notas y proyectos de tu cuenta, incluidos los archivados. También puedes buscar etiquetas desde Mis tareas y guardar hasta veinte combinaciones de filtros.
- En **Mis tareas**, selecciona tareas para archivarlas, restaurarlas, cambiar prioridad o moverlas a un proyecto. La última acción admite deshacer mientras los campos afectados no hayan cambiado. La selección puede incluir tareas ocultas por filtros; la confirmación lo indica.
- Las tareas admiten hasta doce etiquetas y dependencias. La agenda espera a que las dependencias estén completas y rechaza ciclos. Una dependencia diaria se considera completa solo durante ese día. Las citas fijas conservan su horario explícito.
- Los formularios de tarea, evento y nota conservan un borrador local por elemento. Al volver a abrirlos puedes recuperarlo o descartarlo. Los borradores caducan a los siete días, con un máximo de veinte por cuenta, y se borran al cerrar sesión o cambiar de cuenta. No son copias en la nube.
- En **Calendario**, Año muestra los días con actividades y Disponibilidad muestra los huecos de los próximos siete días. Pulsar un hueco prepara un evento; revisa la duración antes de guardarlo.
- Puedes arrastrar eventos entre días en Mes y Semana. Se abre un formulario para revisar el cambio antes de guardarlo; cancelar conserva las fechas originales. En móvil o con teclado, abre el evento y cambia sus fechas.
- Para modificar una fecha de una serie, abre esa ocurrencia y elige **Editar solo esta ocurrencia**. Se conserva el resto de la serie. La excepción se añade al guardar, no al abrir el formulario. Archivar la serie no archiva automáticamente las ocurrencias que ya separaste.
- Puedes fijar una zona horaria por evento; sin zona se conserva el comportamiento de hora local del dispositivo. Las vistas muestran las horas del dispositivo. En una repetición, una hora inexistente por cambio de horario se omite; una hora duplicada usa la primera ocurrencia. Los eventos de todo el día siguen siendo fechas de calendario.
- Cada evento admite hasta cinco avisos y hasta cuatro horas de margen antes y después para traslados. Estos márgenes reservan disponibilidad y se consideran al detectar conflictos; no cambian la duración real del evento exportado.
- **Guardar como plantilla** conserva una configuración privada reutilizable; **Plantillas** permite crear un evento desde el día seleccionado o eliminar una plantilla. Se conservan hasta treinta.
- **Importar calendario** muestra eventos nuevos, duplicados y advertencias antes de añadir nada. Admite archivos de hasta 1 MB y las repeticiones del planificador. Las reglas no admitidas se informan; no se envían invitaciones ni se establece sincronización con Google u Outlook. El plan admite hasta 5000 eventos.
- En **Ajustes**, el horario general se aplica todos los días salvo que actives los horarios por día. Puedes excluir días y reservar una pausa diaria. Los compromisos fijos siguen visibles durante los días de descanso.
- Las horas de silencio aplazan los avisos al final del intervalo. La posposición es configurable entre uno y 1440 minutos. Android recibe la nueva programación al volver a abrir y sincronizar la app; sus permisos y canales se gestionan en Android.
- **Mi progreso** incluye un objetivo diario opcional, comparación de tiempo estimado/registrado y una revisión semanal que tú redactas. Las tareas diarias comparan solo el día actual. No hay penalización por descansar ni sugerencias de IA.

Los cambios web se reciben también en la app Android existente. La versión Android 0.5.0 añade la selección de archivos de calendario; descárgala desde Acerca de. Sigue pendiente validar avisos y archivos en un teléfono real. Los avisos web con la página cerrada y la conexión automática con calendarios externos no están disponibles.


## Copias, cuenta y cambios sin conexión

**Descargar copia de seguridad** guarda tus datos en un archivo que podrás elegir en **Restaurar copia de seguridad**. **Descargar calendario** permite llevar tus eventos a otra aplicación; **Importar calendario** muestra qué se añadirá antes de guardar. Las copias anteriores siguen siendo compatibles.

En **Mi cuenta → Cambiar correo**, escribe la nueva dirección y tu contraseña actual. Confirma los mensajes enviados a ambas direcciones. La cuenta conserva sus tareas, eventos y notas. Para recuperar una contraseña olvidada, usa **Olvidé mi contraseña** y abre el enlace que recibirás.

Si aparece **Revisar cambios**, los datos de ese dispositivo siguen guardados mientras decides qué conservar. Puedes descargar una copia antes de resolver. Al cerrar sesión con cambios pendientes, la aplicación te avisa y ofrece descargarlos; solo se borran al confirmar. No borres los datos del navegador o la app si aún necesitas cambios sin guardar en tu cuenta.
