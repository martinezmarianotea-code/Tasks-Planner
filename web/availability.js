import {occurrences,localStamp,addDays} from './calendar.js';
import {minutes,clock} from './planner.js';
export function freeSlots(state,day){
 const rule=state.settings.weekly?.[new Date(day+'T12:00:00').getDay()];if(rule?.enabled===false)return [];
 const start=minutes(rule?.start||state.settings.start),end=minutes(rule?.end||state.settings.end),origin=localStamp(day),limit=localStamp(addDays(day,1));
 const localMinute=at=>at<=origin?0:at>=limit?1440:new Date(at).getHours()*60+new Date(at).getMinutes();
 const busy=occurrences(state.events,addDays(day,-1),addDays(day,1)).filter(e=>e.busy!==false).map(e=>({start:localMinute(e.startAt-(e.bufferBefore||0)*60000),end:localMinute(e.endAt+(e.bufferAfter||0)*60000)}));
 for(const task of state.tasks.filter(t=>!t.archived&&!t.done&&t.fixed&&t.date===day))busy.push({start:minutes(task.fixed),end:minutes(task.fixed)+task.duration});
 if(state.settings.lunchStart&&state.settings.lunchEnd)busy.push({start:minutes(state.settings.lunchStart),end:minutes(state.settings.lunchEnd)});
 const result=[];let cursor=start;
 for(const b of busy.filter(b=>b.end>start&&b.start<end).sort((a,b)=>a.start-b.start)){if(b.start>cursor)result.push({start:cursor,end:Math.min(b.start,end)});cursor=Math.max(cursor,b.end)}
 if(cursor<end)result.push({start:cursor,end});return result.map(s=>({...s,label:clock(s.start)+' — '+clock(s.end),minutes:s.end-s.start}));
}
