/* The Android container validates the caller's HTTPS origin for every request. */
export const nativeAvailable = () => /TasksPlannerAndroid\/(?:0\.[3-9]\.|[1-9]\d*\.)/.test(navigator.userAgent);
export function nativeRequest(action, payload={}) {
  if(!nativeAvailable())return null;
  try{return JSON.parse(window.prompt('__tasks_planner_native__',JSON.stringify({action,...payload}))||'null')}catch{return null}
}
let lastSchedule='';
export function syncNativeReminders(items) {
  if(!nativeAvailable())return;
  const records=items.filter(r=>!r.dismissed&&r.at>Date.now()).slice(0,500).map(r=>({id:r.id,title:r.title,at:r.at}));
  const serialized=JSON.stringify(records);if(serialized===lastSchedule)return;
  const result=nativeRequest('reminders',{items:records});if(result?.ok)lastSchedule=serialized;
}
export function clearNativeReminders(){lastSchedule='';nativeRequest('reminders',{items:[]})}
