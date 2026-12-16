import test from 'node:test';
import assert from 'node:assert/strict';
import {nativeAvailable,nativeRequest,syncNativeReminders,clearNativeReminders} from '../web/native.js';
import {downloadFile} from '../web/calendar-ui.js';
let requests=[];
Object.defineProperty(globalThis,'navigator',{value:{userAgent:'Fixture TasksPlannerAndroid/0.3.0'},configurable:true});
globalThis.window={prompt:(message,payload)=>{assert.equal(message,'__tasks_planner_native__');requests.push(JSON.parse(payload));return '{"ok":true}'}};
test('sin contenedor Android no se expone el transporte nativo',()=>{
 navigator.userAgent='Fixture Web Browser';assert.equal(nativeAvailable(),false);assert.equal(nativeRequest('export'),null);navigator.userAgent='Fixture TasksPlannerAndroid/0.2.0';assert.equal(nativeAvailable(),false);navigator.userAgent='Fixture TasksPlannerAndroid/0.3.0';assert.equal(nativeAvailable(),true);
});
test('sincroniza solo avisos futuros, omite atendidos y evita reprogramar sin cambios',()=>{
 requests=[];const now=Date.now();const items=[{id:'future',title:'Cita',at:now+60000},{id:'past',title:'Pasada',at:now-60000},{id:'dismissed',title:'Atendida',at:now+60000,dismissed:true}];
 syncNativeReminders(items);syncNativeReminders(items);assert.equal(requests.length,1);assert.equal(requests[0].items.length,1);assert.equal(requests[0].items[0].id,'future');clearNativeReminders();assert.deepEqual(requests[1].items,[]);
});
test('exportación Android envía un archivo al selector nativo sin URLs blob',()=>{
 requests=[];downloadFile('BEGIN:VCALENDAR\r\nEND:VCALENDAR','planner.ics','text/calendar;charset=utf-8');assert.deepEqual(requests[0],{action:'export',content:'BEGIN:VCALENDAR\r\nEND:VCALENDAR',name:'planner.ics',mime:'text/calendar'});
});
test('respuestas no JSON o cancelación nativa no rompen la aplicación',()=>{
 const prompt=window.prompt;window.prompt=()=>null;assert.equal(nativeRequest('reminders',{items:[]}),null);window.prompt=()=>'{bad';assert.equal(nativeRequest('reminders',{items:[]}),null);window.prompt=prompt;
});
