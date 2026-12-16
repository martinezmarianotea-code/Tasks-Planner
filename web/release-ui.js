const container=document.querySelector('#android-release');
if(container){
 try{
  const response=await fetch('/release.json',{cache:'no-store'});if(!response.ok)throw new Error();
  const release=await response.json();const url=new URL(release.url||'https://invalid.invalid');
  if(!release.available||!/^\d+\.\d+\.\d+$/.test(release.version)||!/^([a-f0-9]{64})$/.test(release.sha256)||url.protocol!=='https:'||url.host!=='istnwjlbodcdjdeslebp.supabase.co'||!url.pathname.startsWith('/storage/v1/object/public/app-releases/'))throw new Error();
  container.innerHTML='';
  const text=document.createElement('p');text.textContent=`Android ${release.version} · versión para instalar · ${(release.bytes/1048576).toFixed(2)} MB.`;
  const link=document.createElement('a');link.href=url.href;link.textContent='Descargar para Android';link.className='public-button';
  const hint=document.createElement('p');hint.textContent='Si usas una instalación antigua de desarrollo, exporta una copia y comprueba la sincronización antes de reinstalar la versión de distribución. No se ha publicado en Google Play.';
  const checksum=document.createElement('p');checksum.className='release-checksum';checksum.textContent='Código de verificación: '+release.sha256;const verification=document.createElement('details');const summary=document.createElement('summary');summary.textContent='Comprobar la descarga';verification.append(summary,checksum);
  container.append(text,link,hint,verification);
 }catch{container.textContent='La descarga de distribución todavía no está disponible en esta instancia.'}
}
