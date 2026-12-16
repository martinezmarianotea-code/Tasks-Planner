import test from 'node:test';
import assert from 'node:assert/strict';
import {detachOccurrence,occurrences,eventReminders,eventError,reminderItems,calendarICS} from '../web/calendar.js';
import {dependencyError,blockers} from '../web/task-rules.js';
import {readDrafts,clearDrafts} from '../web/drafts.js';
import {plan} from '../web/planner.js';
const event={id:'e',title:'Serie',date:'2026-10-30',endDate:'2026-10-30',start:'09:00',end:'10:00',allDay:false,repeat:'weekly',remind:15};
const base=()=>({tasks:[{id:'t',title:'Trabajo',project:'p',duration:60,priority:2}],projects:[{id:'p',active:true}],events:[],logs:[],settings:{start:'08:00',end:'18:00',focus:40,rest:10}});
test('edición puntual conserva la serie y permite mover una ocurrencia a otra fecha',()=>{
 const original=structuredClone(event),detached=detachOccurrence(event,'2026-11-06','changed');
 assert.deepEqual(event,original);assert.equal(detached.repeat,'none');assert.equal(detached.seriesDate,'2026-11-06');
 detached.date=detached.endDate='2026-11-07';
 const dates=occurrences([{...event,excludedDates:['2026-11-06']},detached],'2026-10-30','2026-11-14');
 assert.deepEqual(dates.map(e=>e.occurrence),['2026-10-30','2026-11-07','2026-11-13']);
 assert.throws(()=>detachOccurrence(event,'2026-11-05','wrong'));
});
test('avisos múltiples tienen identidad propia y alarmas ICS independientes',()=>{
 const e={...event,repeat:'none',reminders:[0,15,60]},s=base();s.events=[e];
 const items=reminderItems(s,new Date('2026-10-30T09:00:00').getTime());assert.equal(items.length,3);assert.equal(new Set(items.map(i=>i.id)).size,3);
 assert.equal(calendarICS([e]).match(/BEGIN:VALARM/g).length,3);
 assert.deepEqual(eventReminders(event),[15]);assert.deepEqual(eventReminders({...event,reminders:[]}),[]);
 assert.ok(eventError({...event,reminders:[15,15]}));assert.ok(eventError({...event,bufferAfter:241}));
});
test('dependencias bloquean hasta completar y rechazan ciclos indirectos',()=>{
 const tasks=[{id:'a',dependencies:['b']},{id:'b',dependencies:['c']},{id:'c'}];
 assert.ok(dependencyError(tasks,'c',['a']));assert.equal(dependencyError(tasks,'a',['c']),'');
 assert.deepEqual(blockers(tasks[0],tasks),['b']);tasks[1].done=true;assert.deepEqual(blockers(tasks[0],tasks),[]);
 tasks[1].done=false;tasks[1].daily=true;assert.deepEqual(blockers(tasks[0],tasks,[{task:'b',type:'complete',day:'2026-10-30'}],'2026-10-30'),[]);
 assert.ok(dependencyError(tasks,'a',['missing']));
 const s=base();s.tasks[0].dependencies=['missing'];assert.equal(plan(s,'2026-10-30').sessions.length,0);assert.equal(plan(s,'2026-10-30').pending[0].blocked,true);
});
test('descanso semanal y pausa diaria conservan citas y no generan bloques automáticos fuera de disponibilidad',()=>{
 const s=base();s.settings.weekly=Array.from({length:7},()=>({enabled:true,start:'10:00',end:'14:00'}));s.settings.lunchStart='10:30';s.settings.lunchEnd='12:30';
 assert.ok(plan(s,'2026-10-30').sessions.every(t=>t.start>=600&&t.end<=840&&(t.end<=630||t.start>=750)));
 s.settings.weekly[5].enabled=false;let p=plan(s,'2026-10-30');assert.equal(p.sessions.length,0);assert.equal(p.pending.length,1);
 s.tasks.push({id:'fixed',title:'Cita',project:'p',fixed:'09:00',date:'2026-10-30',duration:30});assert.equal(plan(s,'2026-10-30').sessions[0].id,'fixed');
 s.projects[0].archived=true;assert.equal(plan(s,'2026-10-30').sessions.length,0);
});
test('borradores caducan, toleran JSON corrupto y permanecen aislados por cuenta',()=>{
 const map=new Map(),storage={getItem:k=>map.get(k),removeItem:k=>map.delete(k)};
 map.set('planner-drafts:a',JSON.stringify({recent:{at:1000,fields:{title:'Private'}},old:{at:0,fields:{title:'Old'}}}));
 assert.equal(Object.keys(readDrafts(storage,'a',7*86400000)).length,1);assert.deepEqual(readDrafts(storage,'b',1001),{});
 clearDrafts('a',storage);assert.deepEqual(readDrafts(storage,'a'),{});
 map.set('planner-drafts:a','broken');assert.deepEqual(readDrafts(storage,'a'),{});
});

test('zona fija conserva hora durante DST, omite horas inexistentes y elige la primera hora ambigua',async()=>{
 const {zonedStamp}=await import('../web/timezones.js');
 assert.equal(new Date(zonedStamp('2027-03-13','09:00','America/New_York')).toISOString(),'2027-03-13T14:00:00.000Z');
 assert.equal(new Date(zonedStamp('2027-03-14','09:00','America/New_York')).toISOString(),'2027-03-14T13:00:00.000Z');
 assert.ok(Number.isNaN(zonedStamp('2027-03-14','02:30','America/New_York')));
 assert.equal(new Date(zonedStamp('2026-11-01','01:30','America/New_York')).toISOString(),'2026-11-01T05:30:00.000Z');
 const e={...event,date:'2027-03-13',endDate:'2027-03-13',start:'02:30',end:'03:30',repeat:'daily',timeZone:'America/New_York'};
 assert.deepEqual(occurrences([e],'2027-03-13','2027-03-15').map(e=>e.occurrence),['2027-03-13','2027-03-15']);
 assert.ok(eventError({...e,date:'2027-03-14',endDate:'2027-03-14'}));
 const text=calendarICS([{...event,timeZone:'America/New_York',until:'2026-12-31'}]);
 assert.ok(text.includes('BEGIN:VTIMEZONE'));assert.ok(text.includes('DTSTART;TZID=America/New_York:20261030T090000'));
 assert.ok(text.includes('UNTIL=20270101T045900Z'));
});

test('ICS importa reglas compatibles, avisa las no admitidas y evita duplicados después de exportar',async()=>{
 const {parseICS}=await import('../web/ics-import.js');
 const text=calendarICS([{...event,reminders:[0,60],timeZone:'America/Mexico_City',excludedDates:['2026-11-06']}]);
 const parsed=await parseICS(text);assert.equal(parsed.events.length,1);assert.equal(parsed.warnings.length,0);assert.equal(parsed.events[0].repeat,'weekly');assert.deepEqual(parsed.events[0].reminders,[0,60]);
 assert.equal((await parseICS(text,parsed.events)).duplicates,1);
 assert.equal((await parseICS(calendarICS(parsed.events),parsed.events)).duplicates,1);
 assert.equal((await parseICS(text,[event])).duplicates,1);
 const unsupported=text.replace('FREQ=WEEKLY','FREQ=WEEKLY;BYDAY=MO,WE');const result=await parseICS(unsupported);assert.equal(result.events.length,0);assert.equal(result.warnings.length,1);
 await assert.rejects(()=>parseICS('malformed'));await assert.rejects(()=>parseICS('a'.repeat(1000001)));
});
test('silencio nocturno aplaza avisos sin cambiar su identidad y respeta el límite de salida',async()=>{
 const {quietUntil}=await import('../web/notification-rules.js');const settings={quietStart:'22:00',quietEnd:'08:00'},at=new Date('2026-10-30T23:30:00').getTime();
 assert.equal(quietUntil(at,settings),new Date('2026-10-31T08:00:00').getTime());
 const morning=new Date('2026-10-31T08:00:00').getTime();assert.equal(quietUntil(morning,settings),morning);
 const s=base();s.events=[{...event,repeat:'none',start:'23:00',end:'23:30'}];const original=reminderItems(s,at)[0];Object.assign(s.settings,settings);const quiet=reminderItems(s,at)[0];assert.equal(quiet.id,original.id);assert.equal(quiet.at,morning);
});
test('disponibilidad une reservas solapadas e incluye traslados y descansos',async()=>{
 const {freeSlots}=await import('../web/availability.js');const s=base();s.tasks=[];s.events=[{...event,repeat:'none',bufferBefore:30,bufferAfter:30},{...event,id:'b',repeat:'none',start:'09:30',end:'11:00'}];s.settings.lunchStart='13:00';s.settings.lunchEnd='14:00';
 assert.deepEqual(freeSlots(s,'2026-10-30').map(s=>s.label),['08:00 — 08:30','11:00 — 13:00','14:00 — 18:00']);
});

test('zonas fijas aparecen el día local correcto al viajar',async()=>{
 const {dayEntries}=await import('../web/calendar.js');const previous=process.env.TZ;process.env.TZ='America/Los_Angeles';
 try{const s=base();s.events=[{...event,date:'2026-11-02',endDate:'2026-11-02',start:'00:30',end:'01:30',repeat:'none',timeZone:'Asia/Tokyo'}];const entries=dayEntries(s,'2026-11-01');assert.equal(entries.length,1);assert.equal(entries[0].start,'07:30');assert.equal(entries[0].occurrence,'2026-11-02');assert.equal(dayEntries(s,'2026-11-02').length,0)}finally{if(previous===undefined)delete process.env.TZ;else process.env.TZ=previous}
});
