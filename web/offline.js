/* Durable account-scoped snapshots and a compare-and-swap outbox. No credentials. */
const DATABASE = 'planner-device-v1';
let database;
function openDatabase() {
  if (!database) database = new Promise((resolve, reject) => {
    let request;try{request=indexedDB.open(DATABASE,1)}catch{reject(new Error('Este navegador no permite guardar cambios en este dispositivo.'));return;}
    request.onupgradeneeded = () => {
      request.result.createObjectStore('pending');
      request.result.createObjectStore('snapshots');
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(new Error('No se pudo abrir la copia guardada en este dispositivo.'));
  }).catch(error => { database = null; throw error; });
  return database;
}
async function access(store, scope, mutate) {
  if (!scope) throw new Error('Inicia sesión antes de guardar datos locales.');
  const db = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = db.transaction(store, mutate ? 'readwrite' : 'readonly');
    const objectStore = transaction.objectStore(store);
    const request = objectStore.get(scope);
    let result, failure;
    request.onsuccess = () => {
      try { result = mutate ? mutate(request.result, objectStore) : request.result; }
      catch (error) { failure = error; transaction.abort(); }
    };
    transaction.oncomplete = () => resolve(result || null);
    transaction.onabort = transaction.onerror = () => reject(failure || new Error('No se pudo conservar el cambio local. Revisa el espacio del dispositivo.'));
  });
}
export const readPending = scope => access('pending', scope);
export const readSnapshot = scope => access('snapshots', scope);
export const saveSnapshot = (scope, snapshot) => access('snapshots', scope, (_, store) => { store.put(snapshot, scope); return snapshot; });
export function savePending(scope, expectedId, value) {
  return access('pending', scope, (current, store) => {
    if ((current?.id || null) !== (expectedId || null)) throw new Error('Otra pestaña modificó los cambios pendientes. Actualiza antes de continuar.');
    const entry = {...value, owner:scope, id:crypto.randomUUID(), version:1, updatedAt:Date.now()};
    store.put(entry, scope);
    return entry;
  });
}
export const removePending = (scope, expectedId) => access('pending', scope, (current, store) => {
  if (current && current.id !== expectedId) throw new Error('La cola cambió en otra pestaña. No se descartó ningún cambio.');
  store.delete(scope);
  return true;
});
export async function clearDeviceData(scope) {
  if (!scope) return;
  const db = await openDatabase();
  return new Promise((resolve,reject) => {
    const tx = db.transaction(['pending','snapshots'],'readwrite');
    for (const store of ['pending','snapshots']) tx.objectStore(store).delete(scope);
    tx.oncomplete = resolve;
    tx.onerror = tx.onabort = () => reject(new Error('No se pudieron borrar todos los datos locales.'));
  });
}
export const withAccountLock = (scope, action) => navigator.locks
  ? navigator.locks.request('planner-outbox:'+scope, action) : action();

const copy = value => value === undefined ? undefined : structuredClone(value);
export function equal(a,b) {
  if (a === b) return true;
  if (!a || !b || typeof a !== 'object' || typeof b !== 'object' || Array.isArray(a) !== Array.isArray(b)) return false;
  const keys = Object.keys(a);
  return keys.length === Object.keys(b).length && keys.every(key => Object.hasOwn(b,key) && equal(a[key],b[key]));
}
const collections = new Set(['projects','tasks','events','notes','logs']);
const record = value => value && typeof value === 'object' && !Array.isArray(value);
export function mergePlans(base, local, remote, choices={}) {
  const conflicts = [];
  function merge(b,l,r,path) {
    const key = JSON.stringify(path), choice = choices[key] || choices['*'];
    if (choice === 'local') return copy(l);
    if (choice === 'remote') return copy(r);
    if (equal(l,r)) return copy(l);
    if (equal(b,l)) return copy(r);
    if (equal(b,r)) return copy(l);
    if (path.at(-1)==='updatedAt' && Number.isFinite(l) && Number.isFinite(r)) return Math.max(l,r);
    if (path.length===1 && collections.has(path[0]) && [b,l,r].every(list => Array.isArray(list) && list.every(x=>record(x)&&typeof x.id==='string') && new Set(list.map(x=>x.id)).size===list.length)) {
      const maps = [b,l,r].map(list=>new Map(list.map(item=>[item.id,item])));
      return [...new Set([...r,...l,...b].map(item=>item.id))].map(id=>merge(...maps.map(map=>map.get(id)),[...path,id])).filter(value=>value!==undefined);
    }
    if ([b,l,r].every(record)) {
      const result={};
      for (const field of new Set([...Object.keys(b),...Object.keys(l),...Object.keys(r)])) {
        if (['__proto__','constructor','prototype'].includes(field)) continue;
        const value=merge(b[field],l[field],r[field],[...path,field]);
        if(value!==undefined)result[field]=value;
      }
      return result;
    }
    conflicts.push({key,path,local:copy(l),remote:copy(r)});
    return copy(r);
  }
  return {state:merge(base,local,remote,[]),conflicts};
}
export function mergeIntegrity(state) {
  for(const name of collections)if(!Array.isArray(state[name]))return 'No pudimos leer una parte del plan.';
  const projects=new Set(state.projects.map(p=>p.id)),tasks=new Set(state.tasks.map(t=>t.id));
  if(state.tasks.some(t=>!projects.has(t.project)||(t.dependencies||[]).some(id=>!tasks.has(id))))return 'Al combinar los cambios faltan elementos relacionados. Elige una versión completa o restaura una copia revisada.';
  return '';
}
