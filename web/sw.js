const CACHE='planner-v13-release-05';
const ASSETS=['/messages.js','/manifest.webmanifest','/offline.js','/config.js','/drafts.js','/task-rules.js','/timezones.js','/availability.js','/notification-rules.js','/ics-import.js','/','/style.css','/appearance.js','/fonts/inter-latin.woff2','/fonts/manrope-latin.woff2','/icons.js','/preferences-ui.js','/app.js','/operations.js','/help.html','/privacy.html','/about.html','/release-ui.js','/native.js','/progress.js','/calendar.js','/calendar-ui.js','/state.js','/library-ui.js','/planner.js','/cloud.js','/auth-ui.js','/passwords.js','/initial.js','/icon.svg'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS)));self.skipWaiting()});
self.addEventListener('activate',e=>e.waitUntil(Promise.all([self.clients.claim(),caches.keys().then(keys=>Promise.all(keys.filter(k=>k!==CACHE).map(k=>caches.delete(k))))])));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==self.location.origin||u.pathname.startsWith('/api/'))return;e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)))});

self.addEventListener('notificationclick',event=>{
 event.notification.close();
 event.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(async clients=>{
  const target=clients.find(client=>new URL(client.url).origin===self.location.origin);
  if(target){await target.navigate('/?view=reminders');return target.focus()}
  return self.clients.openWindow('/?view=reminders');
 }));
});
