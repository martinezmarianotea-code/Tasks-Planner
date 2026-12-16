import {blockers} from './task-rules.js';
export const dayKey = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
export const minutes = s => { const [h,m] = s.split(':').map(Number); return h*60+m; };
export const clock = n => `${String(Math.floor(n/60)).padStart(2,'0')}:${String(n%60).padStart(2,'0')}`;
export function plan(state, date, now = 0, reservations = []) {
  if (!Number.isFinite(state.settings.focus) || state.settings.focus <= 0) throw new Error('La duración del bloque debe ser positiva.');
  const weekday=new Date(date+'T12:00:00').getDay(), rule=state.settings.weekly?.[weekday];
  const dayStart=rule?.start || state.settings.start, dayEnd=rule?.end || state.settings.end;
  const start = Math.max(minutes(dayStart), now), end = rule?.enabled===false ? start : minutes(dayEnd);
  const active = new Set(state.projects.filter(p=>p.active&&!p.archived).map(p=>p.id));
  const tasks = state.tasks.filter(t=>active.has(t.project) && !t.archived && !t.done && (!t.daily || !state.logs.some(l=>l.task===t.id && l.day===date && l.type==='complete')) && t.skip!==date);
  const fixed = tasks.filter(t=>t.fixed && t.date===date).map(t=>({...t,start:minutes(t.fixed),end:minutes(t.fixed)+t.duration,fixed:true})).concat(reservations).sort((a,b)=>a.start-b.start);
  const conflicts = fixed.filter((t,i)=>fixed.slice(0,i).some(x=>x.end>t.start));
  let busy = fixed.map(t=>({start:t.start,end:t.end}));
  if(state.away && date===dayKey()) busy.push({start:0,end:state.away.until ? Math.max(now, minutes(state.away.until)) : end});
  const sessions = [...fixed], pending=[];
  if(state.settings.lunchStart && state.settings.lunchEnd && minutes(state.settings.lunchEnd)>minutes(state.settings.lunchStart))busy.push({start:minutes(state.settings.lunchStart),end:minutes(state.settings.lunchEnd)});
  const blocked=tasks.filter(t=>!t.fixed&&(!t.date||t.date<=date)&&blockers(t,state.tasks,state.logs,date).length);
  pending.push(...blocked.map(t=>({...t,remaining:t.duration,blocked:true})));
  const flex = tasks.filter(t=>!t.fixed && !blockers(t,state.tasks,state.logs,date).length && (!t.date||t.date<=date)).sort((a,b)=>(b.priority-a.priority)||((a.due||'9999').localeCompare(b.due||'9999')));
  for(const t of flex){
    let left=Math.max(0,t.duration-(state.logs.filter(l=>l.task===t.id&&l.type==='work'&&(!t.daily||l.day===date)).reduce((s,l)=>s+l.seconds/60,0)));
    let cursor=start, part=0;
    if(t.snoozeUntil && dayKey(new Date(t.snoozeUntil))===date) {const d=new Date(t.snoozeUntil);cursor=Math.max(cursor,d.getHours()*60+d.getMinutes()+1);}
    while(left>0){
      busy.sort((a,b)=>a.start-b.start);
      for(const b of busy) if(cursor>=b.start&&cursor<b.end) cursor=b.end;
      const next=busy.find(b=>b.start>=cursor);
      const limit=Math.min(end,next?.start??end), chunk=Math.min(left,state.settings.focus,limit-cursor);
      if(chunk<Math.min(10,left)){if(next){cursor=next.end;continue;}break;}
      const length=Math.ceil(chunk); sessions.push({...t,start:cursor,end:cursor+length,part:++part,fixed:false});busy.push({start:cursor,end:cursor+length});left-=length;cursor+=length;
      if(left>0 && state.settings.rest>0){const restEnd=Math.min(cursor+state.settings.rest,limit);if(restEnd>cursor){sessions.push({id:`break-${t.id}-${part}`,title:'Descanso',start:cursor,end:restEnd,break:true});busy.push({start:cursor,end:restEnd});cursor=restEnd;}}
      if(cursor>=end)break;
    }
    if(left>0)pending.push({...t,remaining:Math.ceil(left)});
  }
  return {sessions:sessions.sort((a,b)=>a.start-b.start),pending,conflicts};
}
