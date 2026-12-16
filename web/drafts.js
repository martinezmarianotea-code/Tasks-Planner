/* Only planner forms opt in. Credentials and account forms never enter this store. */
const PREFIX='planner-drafts:', MAX_AGE=7*86400000;
export function readDrafts(storage, scope, now=Date.now()) {
  try {const raw=storage.getItem(PREFIX+scope)||'{}',data=JSON.parse(raw),current=Object.fromEntries(Object.entries(data).filter(([,d])=>d&&Number.isFinite(d.at)&&now-d.at<MAX_AGE&&d.at<=now&&d.fields&&typeof d.fields==='object').sort((a,b)=>a[1].at-b[1].at).slice(-20));try{if(raw!==JSON.stringify(current)&&storage.setItem)storage.setItem(PREFIX+scope,JSON.stringify(current))}catch{}return current;} catch {return {}}
}
export function clearDrafts(scope, storage=localStorage){try{storage.removeItem(PREFIX+scope)}catch{}}
export function attachDraft(form, key, scope, toast=()=>{}) {
  if(!scope)return ()=>{};
  const storage=localStorage;
  const write=data=>{try{storage.setItem(PREFIX+scope,JSON.stringify(data));return true}catch{toast('No se pudo conservar el borrador en este dispositivo.');return false}};
  const remove=()=>{const data=readDrafts(storage,scope);delete data[key];write(data)};
  const notice=document.createElement('div');notice.className='notice';
  const draft=readDrafts(storage,scope)[key];
  if(draft){const text=document.createElement('p');text.textContent='Hay un borrador local de este formulario. Se conserva durante siete días y se borra al cerrar sesión.';notice.append(text);
    for(const [label,action] of [['Recuperar borrador',()=>{for(const element of form.elements){const value=draft.fields[element.name];if(value===undefined||element.type==='password'||element.type==='file')continue;if(element.type==='checkbox')element.checked=value===true;else if(element.multiple){for(const option of element.options)option.selected=Array.isArray(value)&&value.includes(option.value)}else if(typeof value==='string')element.value=value}form.dispatchEvent(new Event('change',{bubbles:true}));notice.remove()}],['Descartar borrador',()=>{remove();notice.remove()}]]){const button=document.createElement('button');button.type='button';button.className='small';button.textContent=label;button.onclick=action;notice.append(button)}form.prepend(notice)}
  const save=()=>{const fields={};for(const element of form.elements){if(!element.name||['password','file','submit','button'].includes(element.type))continue;fields[element.name]=element.type==='checkbox'?element.checked:element.multiple?Array.from(element.selectedOptions,o=>o.value):element.value}const data=readDrafts(storage,scope);data[key]={at:Date.now(),fields};const entries=Object.entries(data).sort((a,b)=>a[1].at-b[1].at).slice(-20);write(Object.fromEntries(entries))};
  form.addEventListener('input',save);form.addEventListener('change',save);
  return remove;
}
