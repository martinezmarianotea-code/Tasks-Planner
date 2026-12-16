import {dayKey} from './planner.js';
import {addDays,dateLabel,esc} from './calendar.js';
export function weekSummary(logs, end=dayKey()) {
  return Array.from({length:7},(_,i)=>{
    const day=addDays(end,i-6),entries=logs.filter(l=>l.day===day);
    return {day,minutes:Math.round(entries.filter(l=>l.type==='work'&&Number.isFinite(l.seconds)&&l.seconds>0).reduce((sum,l)=>sum+l.seconds,0)/60),completed:entries.filter(l=>l.type==='complete').length};
  });
}
export function progressView(state) {
  const days=weekSummary(state.logs),max=Math.max(1,...days.map(d=>d.minutes));
  const today=days.at(-1).minutes,goal=state.settings.focusGoal||0;
  return `${goal?`<section class="card"><h2>Tu objetivo de enfoque</h2><p>${today} de ${goal} minutos registrados hoy. El descanso no resta progreso.</p><progress value="${Math.min(today,goal)}" max="${goal}" aria-label="Objetivo diario de enfoque"></progress></section>`:''}${comparisonView(state)}<section class="card"><div class="cardhead"><div><h2>Tu semana, paso a paso</h2><p class="muted">Tiempo de enfoque registrado durante los últimos siete días.</p></div><span class="pill">${days.reduce((sum,d)=>sum+d.minutes,0)} min · ${days.reduce((sum,d)=>sum+d.completed,0)} tareas completadas</span></div><div class="history-chart" role="img" aria-label="Enfoque por día: ${days.map(d=>esc(dateLabel(d.day))+': '+d.minutes+' minutos').join('; ')}">${days.map(d=>`<div class="history-column"><span class="history-value">${d.minutes} <small>min</small></span><div class="history-track"><span style="height:${Math.max(d.minutes?4:0,d.minutes/max*100)}%"></span></div><span class="history-day">${esc(dateLabel(d.day,{weekday:'short'}))}</span></div>`).join('')}</div></section>`;
}

export function focusComparison(state,day=dayKey()) {
 const seen=new Set(),logs=state.logs.filter(log=>{if(log.id&&seen.has(log.id))return false;if(log.id)seen.add(log.id);return log.type==='work'&&Number.isFinite(log.seconds)&&log.seconds>0});
 return state.tasks.filter(t=>!t.archived).map(t=>({id:t.id,title:t.title,daily:!!t.daily,estimated:t.duration,actual:Math.round(logs.filter(l=>l.task===t.id&&(!t.daily||l.day===day)).reduce((sum,l)=>sum+l.seconds,0)/60)}));
}
function comparisonView(state){const rows=focusComparison(state).filter(t=>t.actual>0).slice(0,30);return `<section class="card"><h2>Estimación y tiempo real</h2><p class="muted">Tiempo de enfoque registrado por tarea; las tareas diarias muestran solo hoy. No incluye pausas ni cuenta registros duplicados con el mismo identificador.</p>${rows.length?`<div class="comparison-table"><table><thead><tr><th scope="col">Tarea</th><th scope="col">Estimado</th><th scope="col">Real</th><th scope="col">Diferencia</th></tr></thead><tbody>${rows.map(t=>`<tr><th scope="row">${esc(t.title)}${t.daily?' · Hoy':''}</th><td>${t.estimated} min</td><td>${t.actual} min</td><td>${t.actual-t.estimated>0?'+':''}${t.actual-t.estimated} min</td></tr>`).join('')}</tbody></table></div>`:'<p class="muted">Inicia un bloque de enfoque para comparar tus tiempos.</p>'}</section>`}
