import test from 'node:test';
import assert from 'node:assert/strict';
import {addDays,dayDistance,weekStart,monthDays,occurrences,eventError,conflictsFor,calendarICS,foldLine,reminderItems,dayEntries,validDay} from '../web/calendar.js';
import {plan} from '../web/planner.js';
import {normalizeState,parseBackup,backupJSON} from '../web/state.js';
const event=(extra={})=>({id:'event-1',title:'Reunión',date:'2026-10-30',endDate:'2026-10-30',start:'09:00',end:'10:00',allDay:false,busy:true,repeat:'none',remind:15,...extra});
const base=()=>({projects:[{id:'p',name:'Proyecto',color:'#5145cd',active:true}],tasks:[],events:[],notes:[],logs:[],settings:{start:'08:00',end:'18:00',focus:40,rest:10},reminderStatus:{}});
test('fechas, lunes y cuadrícula respetan meses y años bisiestos',()=>{
 assert.equal(addDays('2028-02-28',1),'2028-02-29');assert.equal(addDays('2026-12-31',1),'2027-01-01');
 assert.equal(weekStart('2026-11-01'),'2026-10-26');assert.equal(monthDays('2026-11-15').length,42);assert.equal(monthDays('2026-11-15')[0],'2026-10-26');
 assert.equal(validDay('2026-02-30'),false);assert.equal(dayDistance('2026-03-07','2026-03-09'),2);
});
test('eventos simples y de varios días se incluyen por intersección',()=>{
 assert.equal(occurrences([event()],'2026-10-30','2026-10-30').length,1);
 assert.equal(occurrences([event({endDate:'2026-11-01'})],'2026-10-31','2026-10-31').length,1);
 assert.equal(occurrences([event({end:'00:00',endDate:'2026-10-31'})],'2026-10-31','2026-10-31').length,0);
});
test('todo el día utiliza final exclusivo al día siguiente',()=>{
 const [e]=occurrences([event({allDay:true,endDate:'2026-10-31'})],'2026-10-31','2026-10-31');
 assert.equal(new Date(e.endAt).getDate(),1);assert.equal(new Date(e.endAt).getMonth(),10);
});
test('recurrencias diarias, laborales, semanales y mensuales omiten fechas excluidas',()=>{
 assert.equal(occurrences([event({repeat:'daily',until:'2026-11-02',excludedDates:['2026-10-31']})],'2026-10-30','2026-11-04').length,3);
 assert.deepEqual(occurrences([event({repeat:'weekdays'})],'2026-10-30','2026-11-02').map(e=>e.occurrence),['2026-10-30','2026-11-02']);
 assert.equal(occurrences([event({repeat:'weekly'})],'2026-10-30','2026-11-13').length,3);
 assert.deepEqual(occurrences([event({date:'2027-01-31',endDate:'2027-01-31',repeat:'monthly'})],'2027-01-01','2027-04-01').map(e=>e.occurrence),['2027-01-31','2027-03-31']);
});
test('recurrencia de varios días aparece incluso si empezó antes de la ventana',()=>{
 const list=occurrences([event({date:'2026-10-29',endDate:'2026-10-31',repeat:'weekly'})],'2026-10-30','2026-10-30');assert.equal(list.length,1);assert.equal(list[0].occurrence,'2026-10-29');
});
test('eventos archivados e intervalos excesivos no se expanden',()=>{
 assert.deepEqual(occurrences([event({archived:true})],'2026-10-30','2026-10-31'),[]);
 assert.deepEqual(occurrences([event({repeat:'daily'})],'2026-01-01','2028-01-01'),[]);
});
test('validación rechaza fechas, duración, recordatorios y enlaces inválidos',()=>{
 for(const e of [event({date:'2026-02-30'}),event({end:'08:00'}),event({remind:-1}),event({url:'javascript:alert(1)'}),event({repeat:'weekdays',date:'2026-10-31',endDate:'2026-10-31'}),event({until:'2026-01-01'})])assert.ok(eventError(e));
 assert.equal(eventError(event({allDay:true,start:'',end:''})), '');
});
test('detecta solapamientos, permite eventos consecutivos y no cuenta la propia serie',()=>{
 const [e]=occurrences([event()],'2026-10-30','2026-10-30');
 assert.equal(conflictsFor(e,[event(),event({id:'b',start:'09:30',end:'11:00'})]).length,1);
 assert.equal(conflictsFor(e,[event({id:'b',start:'10:00',end:'11:00'})]).length,0);
 assert.equal(conflictsFor(e,[event({id:'b',start:'09:30',end:'11:00',busy:false})]).length,0);
 assert.equal(conflictsFor(e,[],[{id:'t',title:'Tarea fija',fixed:'09:15',date:'2026-10-30',duration:20}]).length,1);
});
test('agenda automática respeta reservas del calendario y tareas archivadas',()=>{
 const s=base();s.tasks=[{id:'t',project:'p',title:'Trabajo',duration:120,priority:2},{id:'x',project:'p',title:'Archivada',duration:20,priority:3,archived:true}];
 const result=plan(s,'2026-10-30',0,[{id:'e',title:'Cita',calendarEvent:true,start:540,end:600}]);
 assert.ok(result.sessions.some(x=>x.calendarEvent));assert.ok(!result.sessions.some(x=>x.id==='x'));
 assert.ok(result.sessions.filter(x=>!x.calendarEvent).every(x=>x.end<=540||x.start>=600));
});
test('fechas límite y citas aparecen juntas en el calendario',()=>{
 const s=base();s.events=[event()];s.tasks=[{id:'t',title:'Entrega',due:'2026-10-30',duration:30},{id:'x',title:'Oculta',due:'2026-10-30',duration:30,archived:true}];assert.equal(dayEntries(s,'2026-10-30').length,2);
});
test('recordatorios conservan estado y una posposición cambia el momento de aviso',()=>{
 const s=base();s.events=[event()];const now=new Date('2026-10-30T09:00:00').getTime();let items=reminderItems(s,now);assert.equal(items.length,1);assert.equal(items[0].at,now-15*60000);
 s.reminderStatus[items[0].id]={snoozedUntil:now+600000,dismissed:false};items=reminderItems(s,now);assert.equal(items[0].at,now+600000);
 s.tasks=[{id:'t',title:'Entrega',reminderAt:new Date(now).toISOString()}];assert.equal(reminderItems(s,now).length,2);s.tasks[0].done=true;assert.equal(reminderItems(s,now).length,1);
});
test('cambiar la hora de un evento rearma su recordatorio sin heredar un aviso atendido',()=>{
 const s=base();s.events=[event()];const now=new Date('2026-10-30T09:00:00').getTime();const previous=reminderItems(s,now)[0];s.reminderStatus[previous.id]={dismissed:true};s.events[0].start='09:30';const updated=reminderItems(s,now)[0];assert.notEqual(previous.id,updated.id);assert.equal(updated.dismissed,undefined);
});
test('repeticiones quincenales y anuales respetan la fecha original',()=>{
 assert.deepEqual(occurrences([event({repeat:'biweekly'})],'2026-10-30','2026-11-27').map(e=>e.occurrence),['2026-10-30','2026-11-13','2026-11-27']);
 assert.deepEqual(occurrences([event({repeat:'yearly'})],'2026-10-30','2027-11-01').map(e=>e.occurrence),['2026-10-30','2027-10-30']);
 assert.ok(calendarICS([event({repeat:'biweekly'})]).includes('RRULE:FREQ=WEEKLY;INTERVAL=2'));
});
test('ICS incluye identidad estable, recurrencia, excepciones y alarma sin inyección',()=>{
 const text=calendarICS([event({title:'Cita, prueba;\nOtra línea',repeat:'weekly',until:'2026-12-31',excludedDates:['2026-11-06']})],new Date('2026-10-30T00:00:00Z'));
 for(const value of ['VERSION:2.0','UID:event-1@tasks-planner','DTSTAMP:20261030T000000Z','DTSTART:20261030T090000','RRULE:FREQ=WEEKLY;UNTIL=20261231T235900','EXDATE:20261106T090000','TRIGGER:-PT15M','ACTION:DISPLAY','SUMMARY:Cita\\, prueba\\;\\nOtra línea'])assert.ok(text.includes(value),value);
 assert.ok(text.endsWith('END:VCALENDAR\r\n'));
 const allDay=calendarICS([event({allDay:true})]);assert.ok(allDay.includes('DTEND;VALUE=DATE:20261031'));
});
test('ICS pliega a 75 octetos sin cortar caracteres multibyte',()=>{
 const line='SUMMARY:'+('á😀'.repeat(40));const folded=foldLine(line);for(const part of folded.split('\r\n'))assert.ok(new TextEncoder().encode(part).length<=75);assert.equal(folded.replace(/\r\n /g,''),line);
});
test('datos antiguos se amplían sin perder tareas ni proyectos',()=>{
 const old=base();delete old.events;delete old.notes;delete old.reminderStatus;const result=normalizeState(old);assert.equal(result.projects[0].id,'p');assert.deepEqual(result.events,[]);assert.equal(result.settings.sleepHours,8);
});
test('restauración valida formato, IDs, enlaces y no revive temporizadores',()=>{
 const s=normalizeState(base());s.events=[event()];s.timer={started:1};const restored=parseBackup(backupJSON(s));assert.equal(restored.events.length,1);assert.equal(restored.timer,null);
 assert.throws(()=>parseBackup('{malformed'));assert.throws(()=>parseBackup(JSON.stringify({...s,events:[event({url:'javascript:alert(1)'})]})));
 assert.throws(()=>parseBackup(JSON.stringify({...s,events:[event(),event()]})));
 assert.throws(()=>parseBackup(JSON.stringify({format:'tasks-planner',version:99,state:s})));
});


test('índice de calendario no añade un día extra al terminar a medianoche',async()=>{
 const {calendarIndex}=await import('../web/calendar.js');const s=base();s.events=[event({start:'23:00',end:'00:00',endDate:'2026-10-31'}),event({id:'all',allDay:true,endDate:'2026-10-31'})];s.tasks=[{id:'deadline',due:'2026-10-31',title:'Entrega',duration:30}];const index=calendarIndex(s,'2026-10-30','2026-10-31');assert.equal(index.get('2026-10-30').length,2);assert.deepEqual(index.get('2026-10-31').map(e=>e.id),['all','deadline']);
});
