export function dependencyError(tasks, id, dependencies=[]) {
  if(!Array.isArray(dependencies)||dependencies.length>100||dependencies.some(d=>typeof d!=='string'||d===id||!tasks.some(t=>t.id===d))||new Set(dependencies).size!==dependencies.length)return 'Selecciona dependencias existentes, sin incluir la propia tarea.';
  const edges=new Map(tasks.map(t=>[t.id,t.id===id?dependencies:t.dependencies||[]]));edges.set(id,dependencies);
  return taskGraphError([...edges].map(([id,dependencies])=>({id,dependencies})));
}
export function taskGraphError(tasks){
  const edges=new Map(tasks.map(t=>[t.id,t.dependencies||[]])),done=new Set();
  for(const root of edges.keys()){
    if(done.has(root))continue;const active=new Set(),stack=[{id:root,index:0}];
    while(stack.length){const frame=stack.at(-1);active.add(frame.id);const links=edges.get(frame.id)||[];if(frame.index>=links.length){active.delete(frame.id);done.add(frame.id);stack.pop();continue}const next=links[frame.index++];if(!edges.has(next))return 'Hay una dependencia que no existe.';if(active.has(next))return 'Las dependencias formarían un ciclo. Elige otra tarea.';if(!done.has(next))stack.push({id:next,index:0})}
  }
  return '';
}
export function blockers(task,tasks,logs=[],day) {
  return (task.dependencies||[]).filter(id=>{const t=tasks.find(t=>t.id===id);return !t||(!t.done&&!(t.daily&&logs.some(l=>l.task===id&&l.day===day&&l.type==='complete')))});
}
export function parseTags(value){return [...new Set(String(value||'').split(',').map(t=>t.trim()).filter(Boolean))]}
