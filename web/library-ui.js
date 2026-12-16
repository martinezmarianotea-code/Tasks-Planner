import {attachDraft} from './drafts.js';
import {esc} from './calendar.js';
import {icon} from './icons.js';
import {parseBackup, backupJSON} from './state.js';
import {downloadFile} from './calendar-ui.js';
const hostname=url=>{try{return new URL(url).hostname}catch{return 'Enlace'}};
export function libraryView(state, archived=false) {
  const notes=state.notes.filter(n=>!!n.archived===archived).sort((a,b)=>Number(b.pinned)-Number(a.pinned)||(b.updatedAt||0)-(a.updatedAt||0));
  const resources=[...state.tasks,...state.events].filter(item=>!item.archived&&/^https?:\/\//i.test(item.url));
  return `<section class="card"><div class="cardhead"><div><h2>Notas personales</h2><p class="muted">Ideas, listas y detalles que quieres tener a mano.</p></div><div class="row"><button class="small ghost" data-library-action="toggle-archive">${archived?'Ver activas':'Archivadas'}</button><button class="small" data-library-action="new">${icon('plus')} Nueva nota</button></div></div><div class="notes-grid">${notes.map(n=>`<button class="note-card" data-library-action="edit" data-id="${esc(n.id)}"><span class="eyebrow">${n.pinned?'Fijada':'Nota'}${n.archived?' · Archivada':''}</span><strong>${esc(n.title)}</strong><span class="note-body">${esc(n.body.slice(0,300))}${n.body.length>300?'…':''}</span><small>${new Date(n.updatedAt || Date.now()).toLocaleDateString('es-MX')}</small></button>`).join('')||'<p class="muted">No hay notas en esta sección.</p>'}</div></section><section class="card"><div class="cardhead"><h2>Tus enlaces</h2><span class="pill">Desde tareas y eventos</span></div><div class="resource-list">${resources.map(item=>`<a class="resource-item" href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">${icon('external')}<span><strong>${esc(item.title)}</strong><small>${esc(hostname(item.url))}</small></span></a>`).join('')||'<p class="muted">Añade un enlace a una tarea o evento y aparecerá aquí.</p>'}</div></section>`;
}
function noteForm(ctx,id) {
  const previous=ctx.getState().notes.find(n=>n.id===id),note=previous||{id:crypto.randomUUID(),title:'',body:'',pinned:false};
  const dialog=ctx.modal;dialog.setAttribute('aria-labelledby','note-title');
  dialog.innerHTML=`<h2 id="note-title">${previous?'Editar nota':'Nueva nota'}</h2><form class="form" id="note-form"><label>Título<input name="title" required maxlength="200" value="${esc(note.title)}"></label><label>Contenido<textarea name="body" maxlength="20000" rows="10" placeholder="Escribe tus ideas, pendientes o apuntes…">${esc(note.body)}</textarea></label><label class="checkbox-label"><input name="pinned" type="checkbox" ${note.pinned?'checked':''}> Fijar al principio</label><div class="row"><button class="primary" type="submit">Guardar nota</button><button type="button" data-cancel>Cancelar</button>${previous?`<button type="button" class="ghost" data-note-archive>${note.archived?'Restaurar':'Archivar'}</button>`:''}</div></form>`;
  dialog.querySelector('[data-cancel]').onclick=()=>dialog.close();
  const removeDraft=attachDraft(dialog.querySelector('form'),'note:'+(id||'new'),ctx.draftScope,ctx.toast);
  dialog.querySelector('form').onsubmit=async e=>{e.preventDefault();const f=e.target,button=f.querySelector('[type=submit]'),title=f.elements.title.value.trim();if(!title)return ctx.toast('Escribe el título de la nota.');button.disabled=true;const ok=await ctx.change(()=>{const list=ctx.getState().notes,value={...note,title,body:f.elements.body.value,pinned:f.elements.pinned.checked,updatedAt:Date.now()},index=list.findIndex(n=>n.id===id);if(index<0)list.push(value);else list[index]=value});button.disabled=false;if(ok){removeDraft();dialog.close();ctx.toast('Nota guardada.')}};
  dialog.querySelector('[data-note-archive]')?.addEventListener('click',async()=>{if(await ctx.change(()=>{const n=ctx.getState().notes.find(n=>n.id===id);n.archived=!n.archived}))dialog.close()});dialog.showModal();
}
export function handleLibraryAction(button,ctx) {
  const action=button.dataset.libraryAction;
  if(action==='new'||action==='edit')return noteForm(ctx,button.dataset.id);
  if(action==='toggle-archive')return ctx.toggleLibraryArchive();
}
export function exportBackup(state) { downloadFile(backupJSON(state),`tasks-planner-backup-${new Date().toISOString().slice(0,10)}.json`,'application/json'); }
export function restoreBackup(ctx) {
  const dialog=ctx.modal;dialog.setAttribute('aria-labelledby','restore-title');
  dialog.innerHTML='<h2 id="restore-title">Restaurar copia</h2><form class="form"><p class="muted">Selecciona una copia de seguridad de Tasks Planner. Revisaremos el archivo antes de sustituir tus datos. Los temporizadores activos y avisos atendidos no se restauran.</p><label>Copia de seguridad<input type="file" accept=".json,application/json" required></label><div class="notice" role="status" hidden></div><div class="row"><button type="submit" class="primary" disabled>Restaurar esta copia</button><button type="button" data-cancel>Cancelar</button></div></form>';
  const form=dialog.querySelector('form'),feedback=dialog.querySelector('.notice'),submit=form.querySelector('[type=submit]');let candidate=null;
  form.querySelector('input').onchange=async event=>{candidate=null;submit.disabled=true;feedback.hidden=false;const file=event.target.files[0];if(!file)return;try{if(file.size>3500000)throw new Error('El archivo supera 3,5 MB.');candidate=parseBackup(await file.text());feedback.textContent=`La copia contiene ${candidate.tasks.length} tareas, ${candidate.events.length} eventos, ${candidate.notes.length} notas y ${candidate.projects.length} proyectos. Restaurar reemplazará tus datos actuales. Descarga primero una copia de tus datos actuales si quieres conservarla.`;submit.disabled=false}catch(error){feedback.textContent=error.message}};
  dialog.querySelector('[data-cancel]').onclick=()=>dialog.close();
  form.onsubmit=async event=>{event.preventDefault();if(!candidate)return;submit.disabled=true;const ok=await ctx.change(()=>ctx.replaceState(structuredClone(candidate)));submit.disabled=false;if(ok){dialog.close();ctx.toast('Copia restaurada.')}};dialog.showModal();
}
