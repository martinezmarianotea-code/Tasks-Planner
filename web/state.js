import {taskGraphError} from './task-rules.js';
import {eventError, validDay, validTime} from './calendar.js';
export const defaultSettings = {start:'08:00',end:'22:00',focus:40,rest:10,sleepDelay:10,sleepHours:8,notice:10,repeat:5};
export function normalizeState(value) {
  if (!value || !Array.isArray(value.tasks) || !Array.isArray(value.projects) || !Array.isArray(value.logs) || !value.settings || typeof value.settings !== 'object') throw new Error('No se pudo leer el plan. Conserva una copia y vuelve a intentar.');
  const settings={...defaultSettings,...value.settings};
  for(const [name,min,max] of [['focus',5,180],['rest',0,60],['sleepDelay',0,60],['sleepHours',1,16],['notice',0,120],['repeat',1,60]]) if(!Number.isFinite(settings[name]) || settings[name]<min || settings[name]>max)settings[name]=defaultSettings[name];
  if(!validTime(settings.start)||!validTime(settings.end)||settings.start>=settings.end){settings.start=defaultSettings.start;settings.end=defaultSettings.end}
  for(const [key,min,max,fallback] of [['snoozeMinutes',1,1440,10],['focusGoal',0,720,0]])if(!Number.isInteger(settings[key])||settings[key]<min||settings[key]>max)settings[key]=fallback;
  if(!validTime(settings.quietStart)||!validTime(settings.quietEnd)||settings.quietStart===settings.quietEnd){delete settings.quietStart;delete settings.quietEnd}
  if(!Array.isArray(settings.taskViews))settings.taskViews=[];else settings.taskViews=settings.taskViews.filter(v=>v&&typeof v.id==='string'&&typeof v.name==='string'&&v.name.length<=80&&typeof v.query==='string'&&v.query.length<=200&&['all','pending','overdue','done','blocked','archived'].includes(v.filter)&&['priority','due','duration','title'].includes(v.sort)&&typeof v.project==='string').slice(0,20);
  if(!Array.isArray(settings.eventTemplates))settings.eventTemplates=[];else settings.eventTemplates=settings.eventTemplates.filter(e=>!eventError(e)).slice(0,30);
  if(!settings.weeklyReview||typeof settings.weeklyReview!=='object'||typeof settings.weeklyReview.goals!=='string'||typeof settings.weeklyReview.reflection!=='string'||settings.weeklyReview.goals.length>10000||settings.weeklyReview.reflection.length>10000)delete settings.weeklyReview;
  if(settings.weekly && (!Array.isArray(settings.weekly)||settings.weekly.length!==7||settings.weekly.some(r=>!r||typeof r.enabled!=='boolean'||!validTime(r.start)||!validTime(r.end)||r.start>=r.end)))delete settings.weekly;
  if(!validTime(settings.lunchStart)||!validTime(settings.lunchEnd)||settings.lunchStart>=settings.lunchEnd){delete settings.lunchStart;delete settings.lunchEnd}
  return {...value,schemaVersion:2,settings,tasks:value.tasks.map(t=>({...t,subtasks:Array.isArray(t.subtasks)?t.subtasks:[]})),events:Array.isArray(value.events)?value.events:[],notes:Array.isArray(value.notes)?value.notes:[],reminderStatus:value.reminderStatus&&typeof value.reminderStatus==='object'&&!Array.isArray(value.reminderStatus)?value.reminderStatus:{}};
}
export function parseBackup(text) {
  if(new TextEncoder().encode(text).length>3500000)throw new Error('La copia supera el límite de 3,5 MB.');
  let data;try{data=JSON.parse(text)}catch{throw new Error('No pudimos leer este archivo. Elige una copia de seguridad descargada desde Tasks Planner.')}
  if(data.format && (data.format!=='tasks-planner'||data.version!==2))throw new Error('Este formato de copia no es compatible.');
  const state=normalizeState(data.format?data.state:data);
  const id=value=>typeof value==='string'&&/^[\w-]{1,120}$/.test(value);
  const textField=(value,max)=>typeof value==='string'&&value.length<=max;
  if(state.tasks.length>10000||state.projects.length>1000||state.logs.length>100000||state.events.length>5000||state.notes.length>5000)throw new Error('La copia contiene demasiados elementos.');
  for(const list of [state.projects,state.tasks,state.events,state.notes])if(new Set(list.map(x=>x.id)).size!==list.length)throw new Error('Hay identificadores duplicados en la copia.');
  for(const p of state.projects)if(!id(p.id)||!textField(p.name,200)||!/^#[a-f\d]{6}$/i.test(p.color)||typeof p.active!=='boolean')throw new Error('La copia contiene un proyecto inválido.');
  for(const t of state.tasks) {
    if(!id(t.id)||!textField(t.title,200)||!t.title.trim()||!id(t.project)||!Number.isFinite(t.duration)||t.duration<1||t.duration>100000||![1,2,3].includes(t.priority))throw new Error('La copia contiene una tarea inválida.');
    if((t.date&&!validDay(t.date))||(t.due&&!validDay(t.due))||(t.fixed&&!validTime(t.fixed))||(t.url&&!/^https?:\/\//i.test(t.url)))throw new Error('Hay una fecha, hora o enlace de tarea inválido.');
    if(t.reminderAt&&!Number.isFinite(Date.parse(t.reminderAt)))throw new Error('Recordatorio de tarea inválido.');
    if(t.dependencies!==undefined&&(!Array.isArray(t.dependencies)||t.dependencies.length>100||t.dependencies.some(d=>!id(d))||new Set(t.dependencies).size!==t.dependencies.length))throw new Error('Dependencias de tarea inválidas.');
    if(t.tags!==undefined&&(!Array.isArray(t.tags)||t.tags.length>12||t.tags.some(tag=>!textField(tag,40))))throw new Error('Etiquetas de tarea inválidas.');
    if(t.notes&&!textField(t.notes,10000))throw new Error('Notas de tarea inválidas.');
    if(t.subtasks.some(s=>!textField(s.title,500)||typeof s.done!=='boolean'))throw new Error('Subtareas inválidas.');
  }
  const graphError=taskGraphError(state.tasks);if(graphError)throw new Error(graphError);
  for(const e of state.events)if(!id(e.id)||eventError(e))throw new Error('La copia contiene un evento inválido.');
  for(const n of state.notes)if(!id(n.id)||!textField(n.title,200)||!textField(n.body,20000))throw new Error('La copia contiene una nota inválida.');
  if(state.logs.some(l=>!l||!textField(l.type,100)||!Number.isFinite(l.at)||!validDay(l.day)||(l.seconds!=null&&(!Number.isFinite(l.seconds)||l.seconds<0))))throw new Error('La copia contiene registros inválidos.');
  state.timer=null;state.away=null;state.sleep=null;state.reminderStatus={};
  return state;
}
export function backupJSON(state) {return JSON.stringify({format:'tasks-planner',version:2,exportedAt:new Date().toISOString(),state},null,2)}
