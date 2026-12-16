import {eventError,addDays,validDay,occursOn} from './calendar.js';
import {validZone,zonedStamp,zonedParts} from './timezones.js';
function property(line){const colon=line.indexOf(':');if(colon<1)throw new Error('Propiedad de calendario inválida.');const [name,...parameters]=line.slice(0,colon).split(';'),params=Object.fromEntries(parameters.map(p=>{const i=p.indexOf('=');return [p.slice(0,i).toUpperCase(),p.slice(i+1).replace(/^"|"$/g,'')]}));return {name:name.toUpperCase(),params,value:line.slice(colon+1)}}
const unescapeText=value=>value.replace(/\\([nN,;\\])/g,(_,c)=>/[nN]/.test(c)?'\n':c);
function datetime(prop){
 const value=prop?.value||'',day=value.slice(0,4)+'-'+value.slice(4,6)+'-'+value.slice(6,8);
 if(!validDay(day))throw new Error('Fecha fuera del intervalo admitido.');
 if(/^\d{8}$/.test(value))return {day,time:'00:00',allDay:true,zone:''};
 if(!/^\d{8}T\d{6}Z?$/.test(value)||value.slice(13,15)!=='00')throw new Error('Solo se admiten horarios con precisión de minutos.');
 const time=value.slice(9,11)+':'+value.slice(11,13),zone=value.endsWith('Z')?'UTC':prop.params.TZID||'';
 if(zone&&!validZone(zone))throw new Error('Zona horaria no reconocida.');
 if(!/^([01]\d|2[0-3]):[0-5]\d$/.test(time)||!Number.isFinite(zonedStamp(day,time,zone)))throw new Error('Hora inválida o inexistente.');
 return {day,time,zone,allDay:false};
}
function duration(value){const m=/^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?$/.exec(value||'');if(!m||!m.slice(1).some(Boolean))throw new Error('Duración no admitida.');return Number(m[1]||0)*1440+Number(m[2]||0)*60+Number(m[3]||0)}
async function identifier(uid){const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(uid));return 'ics-'+Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('')}
export async function parseICS(text,existing=[]){
 if(typeof text!=='string'||new TextEncoder().encode(text).length>1000000)throw new Error('El calendario supera 1 MB.');
 const lines=text.replace(/^\uFEFF/,'').replace(/\r\n|\r/g,'\n').replace(/\n[ \t]/g,'').split('\n').filter(Boolean);
 if(lines[0]!=='BEGIN:VCALENDAR'||lines.at(-1)!=='END:VCALENDAR')throw new Error('Selecciona un archivo de calendario completo.');
 const blocks=[];let current=null,alarm=null,level=0;
 for(const line of lines){if(line==='BEGIN:VEVENT'){if(current)throw new Error('Eventos anidados inválidos.');current={properties:[],alarms:[]};level=0;continue}if(!current)continue;if(line==='END:VEVENT'){if(alarm||level)throw new Error('Evento incompleto.');blocks.push(current);current=null;continue}if(line==='BEGIN:VALARM'){alarm=[];continue}if(line==='END:VALARM'){if(!alarm)throw new Error('Alarma inválida.');current.alarms.push(alarm);alarm=null;continue}if(line.startsWith('BEGIN:')){level++;continue}if(line.startsWith('END:')){level--;continue}if(level)continue;(alarm||current.properties).push(property(line))}
 if(current||blocks.length>5000)throw new Error('Calendario incompleto o con más de 5000 eventos.');
 const events=[],warnings=[],seen=new Set(existing.map(e=>e.id));let duplicates=0,steps=0;const knownUIDs=new Set(existing.map(e=>e.importUID||encodeURIComponent(e.id)+'@tasks-planner'));
 for(let index=0;index<blocks.length;index++)try{
  const block=blocks[index],all=name=>block.properties.filter(p=>p.name===name),one=name=>all(name)[0],uid=one('UID')?.value;
  if(!uid||uid.length>2000)throw new Error('No se puede reconocer este evento para comprobar si ya existe.');if(one('RECURRENCE-ID')||one('RDATE'))throw new Error('Contiene excepciones modificadas o fechas adicionales no admitidas.');
  if(one('STATUS')?.value==='CANCELLED'){warnings.push(`Evento ${index+1}: cancelado; no se importó.`);continue}
  const id=await identifier(uid);if(seen.has(id)||knownUIDs.has(uid)){duplicates++;continue}
  const start=datetime(one('DTSTART'));let end=one('DTEND')?datetime(one('DTEND')):null;
  if(!end){const length=one('DURATION')?duration(one('DURATION').value):start.allDay?1440:60;if(length<=0||length>366*1440)throw new Error('Duración fuera de límite.');if(start.allDay){if(length%1440)throw new Error('Duración de día completo inválida.');end={...start,day:addDays(start.day,length/1440)}}else{const at=zonedStamp(start.day,start.time,start.zone)+length*60000;if(start.zone){const p=zonedParts(at,start.zone);end={...start,day:`${p.year}-${p.month}-${p.day}`,time:`${p.hour}:${p.minute}`}}else{const d=new Date(at);end={...start,day:`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`,time:d.toTimeString().slice(0,5)}}}}
  if(start.allDay!==end.allDay||start.zone!==end.zone)throw new Error('Inicio y fin deben usar el mismo tipo de fecha y zona.');
  const event={id,importUID:uid,title:unescapeText(one('SUMMARY')?.value||'Evento importado'),date:start.day,endDate:start.allDay?addDays(end.day,-1):end.day,start:start.time,end:end.time,allDay:start.allDay,timeZone:start.zone,repeat:'none',busy:one('TRANSP')?.value!=='TRANSPARENT',notes:unescapeText(one('DESCRIPTION')?.value||''),location:unescapeText(one('LOCATION')?.value||''),url:one('URL')?.value||'',excludedDates:[],remind:null,reminders:[],updatedAt:Date.now()};
  if(one('RRULE')){const rule=Object.fromEntries(one('RRULE').value.split(';').map(p=>p.split('=')));if(Object.keys(rule).some(k=>!['FREQ','INTERVAL','BYDAY','UNTIL','COUNT'].includes(k)))throw new Error('La regla de repetición contiene opciones no admitidas.');const interval=Number(rule.INTERVAL||1);event.repeat={DAILY:'daily',WEEKLY:interval===2?'biweekly':'weekly',MONTHLY:'monthly',YEARLY:'yearly'}[rule.FREQ];if(!event.repeat||![1,2].includes(interval)||(interval===2&&rule.FREQ!=='WEEKLY'))throw new Error('Intervalo de repetición no admitido.');if(rule.BYDAY){if(rule.FREQ==='WEEKLY'&&interval===1&&rule.BYDAY==='MO,TU,WE,TH,FR')event.repeat='weekdays';else throw new Error('Los días de repetición no están admitidos.')}if(rule.UNTIL){const until=datetime({value:rule.UNTIL,params:{}});if(until.zone==='UTC'&&start.zone){const p=zonedParts(zonedStamp(until.day,until.time,'UTC'),start.zone);event.until=`${p.year}-${p.month}-${p.day}`}else event.until=until.day}if(rule.COUNT){const count=Number(rule.COUNT);if(!Number.isInteger(count)||count<1||count>5000||rule.UNTIL)throw new Error('Cantidad de repeticiones no admitida.');let n=0,day=start.day;for(;day<='2100-12-31';day=addDays(day,1)){if(++steps>100000)throw new Error('La expansión de repeticiones supera el límite de importación.');if(occursOn(event,day)&&++n===count)break;}if(n!==count)throw new Error('La serie supera las fechas admitidas.');event.until=day}}
  for(const excluded of all('EXDATE'))for(const value of excluded.value.split(',')){const d=datetime({...excluded,value});if(d.allDay!==start.allDay||d.zone!==start.zone)throw new Error('La excepción debe usar la zona del evento.');event.excludedDates.push(d.day)}
  for(const alarm of block.alarms){const trigger=alarm.find(p=>p.name==='TRIGGER');if(!trigger||!trigger.value.startsWith('-')||trigger.params.RELATED==='END'){warnings.push(`Evento ${index+1}: una alarma no relativa al inicio no se importó.`);continue}const value=duration(trigger.value.slice(1));if(value<=10080)event.reminders.push(value);else warnings.push(`Evento ${index+1}: alarma anterior a una semana omitida.`)}
  event.reminders=[...new Set(event.reminders)];const error=eventError(event);if(error)throw new Error(error);seen.add(id);events.push(event);
 }catch(error){warnings.push(`Evento ${index+1}: ${error.message}`)}
 return {events,duplicates,warnings};
}
