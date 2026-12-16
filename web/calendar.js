import {quietUntil} from './notification-rules.js';
import {validZone,zonedStamp,timezoneICS,utcICS} from './timezones.js';
/* Pure calendar rules: local wall-clock dates, bounded recurrence and iCalendar. */
import {dayKey} from './planner.js';
export const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const localDate = day => new Date(`${day}T12:00:00`);
export function addDays(day, count) { const d = localDate(day); d.setDate(d.getDate() + count); return dayKey(d); }
export function dayDistance(a, b) { return Math.round((Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 86400000); }
export function validDay(value) { return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value) && value >= '1900-01-01' && value <= '2100-12-31' && dayKey(localDate(value)) === value; }
export const validTime = value => typeof value === 'string' && /^([01]\d|2[0-3]):[0-5]\d$/.test(value);
export function monthShift(day, offset) { const d = localDate(day); d.setDate(1); d.setMonth(d.getMonth() + offset); return dayKey(d); }
export function weekStart(day) { return addDays(day, -(localDate(day).getDay() + 6) % 7); }
export function monthDays(day) { const first = day.slice(0, 7) + '-01', start = weekStart(first); return Array.from({length:42}, (_, i) => addDays(start, i)); }
export const dateLabel = (day, options = {day:'numeric', month:'long'}) => localDate(day).toLocaleDateString('es-MX', options);
export const localStamp = (day, time = '00:00') => new Date(`${day}T${time}:00`).getTime();
export function detachOccurrence(event, day, id) {
  if (!event || event.repeat === 'none' || !validDay(day) || !occursOn(event,day)) throw new Error('Esta fecha no pertenece a la serie.');
  return {...event,id,importUID:undefined,date:day,endDate:addDays(day,dayDistance(event.date,event.endDate || event.date)),repeat:'none',until:'',excludedDates:[],seriesId:event.id,seriesDate:day,archived:false};
}
export function excludeDate(event,day){const dates=[...new Set([...(event.excludedDates||[]),day])];if(!validDay(day)||dates.length>1000)throw new Error('La serie admite hasta 1000 fechas omitidas.');event.excludedDates=dates;}
export const eventReminders = event => event.reminders ?? (event.remind == null ? [] : [event.remind]);
export function eventError(e) {
  if (!e || typeof e !== 'object') return 'Evento inválido.';
  if (typeof e.id !== 'string' || !e.id || e.id.length > 120) return 'Identificador de evento inválido.';
  if(typeof e.allDay!=='boolean'||(e.busy!==undefined&&typeof e.busy!=='boolean'))return 'Tipo de evento inválido.';
  if(e.importUID!==undefined&&(typeof e.importUID!=='string'||e.importUID.length>2000||/[\r\n]/.test(e.importUID)))return 'La información del evento importado no es válida.';
  if(e.timeZone && !validZone(e.timeZone))return 'Elige una zona horaria válida.';
  if(!e.allDay && e.timeZone && validDay(e.date) && validDay(e.endDate||e.date) && validTime(e.start) && validTime(e.end)){const start=zonedStamp(e.date,e.start,e.timeZone),end=zonedStamp(e.endDate||e.date,e.end,e.timeZone);if(!Number.isFinite(start)||!Number.isFinite(end)||end<=start)return 'El horario no existe en esa zona por el cambio de hora, o el fin no es posterior al inicio.';}
  if (typeof e.title !== 'string' || !e.title.trim() || e.title.length > 200) return 'Escribe un título de hasta 200 caracteres.';
  if (!validDay(e.date) || !validDay(e.endDate || e.date)) return 'Elige fechas válidas entre 1900 y 2100.';
  if ((e.endDate || e.date) < e.date || dayDistance(e.date, e.endDate || e.date) > 365) return 'El fin debe ser posterior al inicio y estar dentro de un año.';
  if (!e.allDay && (!validTime(e.start) || !validTime(e.end) || `${e.endDate || e.date}T${e.end}` <= `${e.date}T${e.start}`)) return 'La hora de fin debe ser posterior al inicio.';
  if (!['none','daily','weekdays','weekly','biweekly','monthly','yearly'].includes(e.repeat || 'none')) return 'Repetición inválida.';
  if (e.repeat === 'weekdays' && [0,6].includes(localDate(e.date).getDay())) return 'Para repetir de lunes a viernes, elige un día de inicio entre semana.';
  if (e.until && (!validDay(e.until) || e.until < e.date)) return 'El fin de repetición debe ser igual o posterior al primer evento.';
  if (e.reminders !== undefined && (!Array.isArray(e.reminders) || e.reminders.length > 5 || new Set(e.reminders).size !== e.reminders.length || e.reminders.some(v=>!Number.isInteger(v)||v<0||v>10080))) return 'Elige hasta cinco avisos diferentes entre cero y una semana.';
  for(const field of ['bufferBefore','bufferAfter']) if(e[field] !== undefined && (!Number.isInteger(e[field])||e[field]<0||e[field]>240)) return 'El traslado debe estar entre cero y 240 minutos.';
  if (e.remind !== null && e.remind !== undefined && (!Number.isInteger(e.remind) || e.remind < 0 || e.remind > 10080)) return 'Recordatorio inválido.';
  for (const field of ['notes','location','url']) if (e[field] != null && (typeof e[field] !== 'string' || e[field].length > (field === 'notes' ? 10000 : 2000))) return 'El texto del evento es demasiado largo.';
  if(e.url){try{if(!['http:','https:'].includes(new URL(e.url).protocol)||/[\r\n]/.test(e.url))return 'Usa un enlace http o https.'}catch{return 'Usa un enlace válido http o https.'}}
  if (e.excludedDates && (!Array.isArray(e.excludedDates) || e.excludedDates.length > 1000 || !e.excludedDates.every(validDay))) return 'Excepciones de repetición inválidas.';
  return '';
}
export function occursOn(event, day) {
  if (day < event.date || (event.until && day > event.until) || event.excludedDates?.includes(day)) return false;
  const repeat = event.repeat || 'none';
  if (repeat === 'none') return day === event.date;
  if (repeat === 'daily') return true;
  const weekday = localDate(day).getDay();
  if (repeat === 'weekdays') return weekday > 0 && weekday < 6;
  if (repeat === 'weekly') return weekday === localDate(event.date).getDay();
  if (repeat === 'biweekly') return dayDistance(event.date,day)%14===0;
  if (repeat === 'yearly') return day.slice(5)===event.date.slice(5);
  return localDate(day).getDate() === localDate(event.date).getDate();
}
export function occurrences(events = [], from, to) {
  if (!validDay(from) || !validDay(to) || from > to || dayDistance(from,to) > 400) return [];
  const result = [];
  for (const event of events) {
    if (event.archived || eventError(event)) continue;
    const span = dayDistance(event.date, event.endDate || event.date);
    const first = addDays(from, -span-(event.timeZone&&!event.allDay?2:0)), last=addDays(to,event.timeZone&&!event.allDay?2:0), begin = first < event.date ? event.date : first;
    for (let day = begin; day <= last; day = addDays(day,1)) {
      if (event.repeat === 'none' && day > event.date) break;
      if (!occursOn(event, day)) continue;
      const endDate = addDays(day, span);
      const startAt = zonedStamp(day, event.allDay ? '00:00' : event.start,event.allDay?'':event.timeZone);
      const endAt = zonedStamp(event.allDay ? addDays(endDate,1) : endDate, event.allDay ? '00:00' : event.end,event.allDay?'':event.timeZone);
      if(!Number.isFinite(startAt)||!Number.isFinite(endAt)||endAt<=startAt)continue;
      if (endAt <= localStamp(from) || startAt >= localStamp(addDays(to,1))) continue;
      result.push({...event, occurrence: day, endDate, startAt, endAt, key: `${event.id}@${day}`});
    }
  }
  return result.sort((a,b) => a.startAt - b.startAt || a.title.localeCompare(b.title));
}
export function calendarIndex(state,from,to){
  const index=new Map();
  if(!validDay(from)||!validDay(to)||from>to||dayDistance(from,to)>400)return index;
  const put=(day,entry)=>{if(!index.has(day))index.set(day,[]);index.get(day).push(entry)};
  for(const event of occurrences(state.events,from,to)){
    const begin=dayKey(new Date(event.startAt)),end=dayKey(new Date(event.endAt-1));
    const entry={...event,...(event.timeZone&&!event.allDay?{start:new Date(event.startAt).toTimeString().slice(0,5),end:new Date(event.endAt).toTimeString().slice(0,5),endDate:dayKey(new Date(event.endAt))}:{}),kind:'event'};
    for(let day=begin<from?from:begin;day<=end&&day<=to;day=addDays(day,1))put(day,entry);
  }
  for(const task of state.tasks){
    const day=task.fixed?task.date:task.due;
    if(task.archived||!day||day<from||day>to)continue;
    put(day,{...task,kind:'task',key:`task:${task.id}`,startAt:localStamp(day,task.fixed||'23:59'),endAt:localStamp(day,task.fixed||'23:59')+task.duration*60000});
  }
  for(const items of index.values())items.sort((a,b)=>a.startAt-b.startAt);
  return index;
}
export function dayEntries(state,day){return calendarIndex(state,day,day).get(day)||[]}
export function conflictsFor(event, events, tasks = []) {
  const candidates = occurrences(events.filter(e => e.id !== event.id && e.busy !== false), dayKey(new Date(event.startAt-(event.bufferBefore||0)*60000)), dayKey(new Date(event.endAt+(event.bufferAfter||0)*60000)));
  const fixed = tasks.filter(t => !t.archived && !t.done && t.fixed && t.date).map(t => ({title:t.title,startAt:localStamp(t.date,t.fixed),endAt:localStamp(t.date,t.fixed)+t.duration*60000}));
  return [...candidates,...fixed].filter(e => e.startAt-(e.bufferBefore||0)*60000 < event.endAt+(event.bufferAfter||0)*60000 && e.endAt+(e.bufferAfter||0)*60000 > event.startAt-(event.bufferBefore||0)*60000);
}
export function reminderItems(state, now = Date.now()) {
  const from = addDays(dayKey(new Date(now)),-7), to = addDays(dayKey(new Date(now)),35);
  const statuses = state.reminderStatus || {};
  const items = occurrences(state.events,from,to).flatMap(e => eventReminders(e).map(remind => ({id:`event:${e.key}:${e.startAt}:${remind}`,title:e.title,at:e.startAt-remind*60000,startAt:e.startAt,kind:'event',source:e.id,day:e.occurrence})));
  for (const t of state.tasks) if (!t.archived && !t.done && t.reminderAt && Number.isFinite(Date.parse(t.reminderAt))) items.push({id:`task:${t.id}:${t.reminderAt}`,title:t.title,at:Date.parse(t.reminderAt),startAt:Date.parse(t.reminderAt),kind:'task',source:t.id});
  return items.map(item => ({...item,...statuses[item.id],originalAt:item.at,at:quietUntil(statuses[item.id]?.snoozedUntil || item.at,state.settings)})).filter(item => item.at >= now-7*86400000 && item.at <= now+35*86400000).sort((a,b) => a.at-b.at);
}
const icsText = value => String(value || '').replace(/\\/g,'\\\\').replace(/\r\n|\r|\n/g,'\\n').replace(/;/g,'\\;').replace(/,/g,'\\,');
const icsDay = value => value.replaceAll('-','');
const icsDateTime = (day,time) => `${icsDay(day)}T${time.replace(':','')}00`;
export function foldLine(line) {
  const encoder = new TextEncoder(); const chunks=[]; let chunk='',length=0;
  for (const char of line) { const bytes=encoder.encode(char).length; if(length+bytes>75){chunks.push(chunk);chunk=' '+char;length=1+bytes}else{chunk+=char;length+=bytes} }
  chunks.push(chunk);return chunks.join('\r\n');
}
export function calendarICS(events, now = new Date()) {
  const lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Tasks Planner//Calendar//ES','CALSCALE:GREGORIAN','X-WR-CALNAME:Tasks Planner'];
  for(const zone of new Set(events.filter(e=>!e.archived&&!e.allDay&&!eventError(e)&&e.timeZone).map(e=>e.timeZone)))lines.push(...timezoneICS(zone));
  for (const e of events.filter(e=>!e.archived && !eventError(e))) {
    const allDay=e.allDay, endDate=e.endDate || e.date;
    lines.push('BEGIN:VEVENT',`UID:${e.importUID||encodeURIComponent(e.id)+'@tasks-planner'}`,`DTSTAMP:${now.toISOString().replace(/[-:]/g,'').replace(/\.\d{3}/,'')}`,`SUMMARY:${icsText(e.title)}`);
    lines.push(allDay?`DTSTART;VALUE=DATE:${icsDay(e.date)}`:`DTSTART${e.timeZone?';TZID='+e.timeZone:''}:${icsDateTime(e.date,e.start)}`);
    lines.push(allDay?`DTEND;VALUE=DATE:${icsDay(addDays(endDate,1))}`:`DTEND${e.timeZone?';TZID='+e.timeZone:''}:${icsDateTime(endDate,e.end)}`);
    if(e.notes)lines.push(`DESCRIPTION:${icsText(e.notes)}`);
    if(e.location)lines.push(`LOCATION:${icsText(e.location)}`);
    if(e.url)lines.push(`URL:${e.url.replace(/[\r\n]/g,'')}`);
    lines.push(`TRANSP:${e.busy===false?'TRANSPARENT':'OPAQUE'}`);
    const freq={daily:'DAILY',weekdays:'WEEKLY;BYDAY=MO,TU,WE,TH,FR',weekly:'WEEKLY',biweekly:'WEEKLY;INTERVAL=2',monthly:'MONTHLY',yearly:'YEARLY'}[e.repeat];
    if(freq)lines.push(`RRULE:FREQ=${freq}${e.until?`;UNTIL=${allDay?icsDay(e.until):(e.timeZone?utcICS(zonedStamp(e.until,'23:59',e.timeZone)):icsDateTime(e.until,'23:59'))}`:''}`);
    if(freq && e.excludedDates?.length)lines.push(`${allDay?'EXDATE;VALUE=DATE':e.timeZone?'EXDATE;TZID='+e.timeZone:'EXDATE'}:${e.excludedDates.map(d=>allDay?icsDay(d):icsDateTime(d,e.start)).join(',')}`);
    for(const remind of eventReminders(e))lines.push('BEGIN:VALARM','ACTION:DISPLAY',`TRIGGER:-PT${remind}M`,`DESCRIPTION:${icsText(e.title)}`,'END:VALARM');
    lines.push('END:VEVENT');
  }
  lines.push('END:VCALENDAR');return lines.map(foldLine).join('\r\n')+'\r\n';
}
