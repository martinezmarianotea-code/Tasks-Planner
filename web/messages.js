import {zoneLabel} from './timezones.js';
/* User-facing language. Provider errors and implementation fields stay out of the UI. */
export function serviceMessage(message,status,code){
 const value=String(message||'');
 if(['40001','PT409'].includes(code)||status===409)return 'Otro dispositivo guardó cambios. Revisa las diferencias antes de continuar.';
 if(/Transfer ownership/i.test(value))return 'Transfiere la propiedad antes de eliminar esta cuenta.';
 if(/Sign in again with your password/i.test(value))return 'Vuelve a introducir tu contraseña para confirmar esta acción.';
 if(/Cannot change your own role/i.test(value))return 'No puedes cambiar tus propios permisos.';
 if(/Protected role/i.test(value))return 'Esta cuenta tiene permisos protegidos.';
 if(/Reopen the request/i.test(value))return 'Reabre la solicitud antes de responder.';
 if(/Request unavailable/i.test(value))return 'Esa solicitud no está disponible para tu cuenta.';
 if(/Account unavailable/i.test(value))return 'Esa cuenta ya no está disponible.';
 if(status===429||code==='PT429')return 'Has realizado varias solicitudes. Espera unos minutos antes de volver a intentar.';
 if(status===503||code==='PT503')return 'El servicio está en mantenimiento. Puedes consultar tus datos y conservar tus cambios para más tarde.';
 if(status===401)return 'Tu sesión terminó. Vuelve a iniciar sesión.';
 if(status===403||code==='42501')return 'Tu cuenta no tiene permiso para realizar esta acción.';
 if(/limit exceeded/i.test(value)||status===413)return 'Tu plan alcanzó el límite permitido. Descarga una copia y reduce elementos antes de volver a intentar.';
 if(status===400||code==='22023')return 'No pudimos completar ese cambio. Revisa los datos del formulario.';
 return 'No pudimos completar la acción. Conserva tus cambios y vuelve a intentar.';
}
const names={title:'Título',name:'Nombre',body:'Contenido',notes:'Notas',duration:'Duración en minutos',priority:'Prioridad',done:'Completada',archived:'Archivada',active:'Activo',daily:'Repetir cada día',date:'Fecha',endDate:'Fecha de fin',start:'Inicio',end:'Fin',allDay:'Todo el día',busy:'Reservar horario',repeat:'Repetición',until:'Repetir hasta',location:'Lugar',url:'Enlace',remind:'Aviso previo en minutos',reminders:'Avisos previos en minutos',tags:'Etiquetas',subtasks:'Pasos',fixed:'Hora fija',due:'Fecha límite',context:'Contexto',pinned:'Fijada',timeZone:'Zona horaria',bufferBefore:'Traslado previo en minutos',bufferAfter:'Tiempo posterior en minutos',focus:'Enfoque en minutos',rest:'Descanso en minutos',goals:'Objetivos',reflection:'Reflexión',from:'Anterior',to:'Nuevo',role:'Permiso',kind:'Actividad',seconds:'Tiempo en segundos',started:'Inicio',at:'Momento',type:'Actividad',status:'Estado'};
const hidden=new Set(['id','task','project','updatedAt','createdAt','schemaVersion','seriesId','seriesDate','importUID','startAt','endAt','key','dependencies','reminderStatus','actor_id','target_id','ticket_id']);
const values={member:'Usuario',support:'Soporte',admin:'Administrador',owner:'Propietario',none:'No se repite',daily:'Cada día',weekdays:'Lunes a viernes',weekly:'Cada semana',biweekly:'Cada dos semanas',monthly:'Cada mes',yearly:'Cada año',work:'Enfoque',rest:'Descanso',open:'Abierta',closed:'Cerrada',in_progress:'En atención',waiting:'Esperando respuesta',normal:'Normal',low:'Baja',high:'Alta'};
export function fieldLabel(field){return names[field]||'Información del elemento'}
export function describeValue(value,field='',depth=0){
 if(value===undefined)return 'Elemento eliminado';if(value===null)return 'Sin información';if(typeof value==='boolean')return value?'Sí':'No';
 if(typeof value==='string')return field==='timeZone'?zoneLabel(value):values[value]||value||'Sin texto';
 if(typeof value==='number')return ['at','started'].includes(field)?new Date(value).toLocaleString('es-MX'):String(value);
 if(depth>4)return 'Más información guardada';
 if(Array.isArray(value))return value.length?value.slice(0,30).map(v=>describeValue(v,field,depth+1)).join('\n'):'Sin elementos';
 return Object.entries(value).filter(([key])=>!hidden.has(key)).slice(0,30).map(([key,v])=>fieldLabel(key)+': '+describeValue(v,key,depth+1)).join('\n')||'Sin información adicional';
}
