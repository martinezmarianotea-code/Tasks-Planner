"""Offline durability, concurrency, conflict resolution and logout with synthetic identities."""
from pathlib import Path
from urllib.parse import urlsplit
import copy,json,mimetypes,time
from playwright.sync_api import sync_playwright,expect
from browser_runtime import chromium_path
ROOT=Path(__file__).resolve().parents[1];BASE='https://tasks-planner-two.vercel.app';API='https://fixture.supabase.co'
initial=json.loads((ROOT/'web/initial.js').read_text().removeprefix('export default ').strip().rstrip(';'))
initial['tasks']=[{'id':'task-a','project':'personal','title':'Original','priority':2,'duration':30,'subtasks':[]}]
remote={'state':copy.deepcopy(initial),'revision':1};network=True
session={'access_token':'fixture-token','refresh_token':'fixture-refresh','expires_at':int(time.time())+3600,'user':{'id':'A','email':'a@example.invalid'}}
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path=chromium_path(p))
 context=browser.new_context(service_workers='block',accept_downloads=True)
 def assets(route):
  path=ROOT/'web'/(urlsplit(route.request.url).path.lstrip('/') or 'index.html')
  if path.is_file():route.fulfill(body=path.read_bytes(),content_type=mimetypes.guess_type(str(path))[0] or 'application/octet-stream')
  else:route.abort()
 context.route(BASE+'/**',assets)
 context.route('**/config.js',lambda r:r.fulfill(body=f"export default {{mode:'supabase',url:'{API}',key:'sb_publishable_fixture'}};",content_type='application/javascript'))
 def auth(route):
  if not network:route.abort();return
  route.fulfill(json={} if '/logout' in route.request.url else session)
 context.route(API+'/auth/v1/**',auth)
 def rest(route):
  if not network:route.abort();return
  if 'planner_role' in route.request.url:route.fulfill(json='member');return
  if 'planner_service_status' in route.request.url:route.fulfill(json={'maintenance':False,'message':''});return
  if '/rpc/save_planner_state' in route.request.url:
   body=route.request.post_data_json
   if body['expected_revision']!=remote['revision']:route.fulfill(status=409,json={'code':'40001'});return
   remote['state']=copy.deepcopy(body['new_body']);remote['revision']+=1;route.fulfill(json={'revision':remote['revision']});return
  route.fulfill(json=[{'revision':remote['revision'],'body':remote['state']}])
 context.route(API+'/rest/v1/**',rest)
 context.add_init_script('''if(!sessionStorage.getItem('fixture-init')){localStorage.setItem('planner-auth:https://fixture.supabase.co',JSON.stringify(%s));sessionStorage.setItem('fixture-init','1')}'''%json.dumps(session))
 page=context.new_page();errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
 page.goto(BASE);page.get_by_role('heading',name='Tu día, con intención.').wait_for()
 def pending(target):return target.evaluate("async()=> (await import('/offline.js')).readPending('A')")
 def tasks(target):target.locator('.nav [data-view=tasks]').click()
 def edit(target,title):
  target.locator('[data-action=edit][data-id=task-a]').click();target.locator('#task-form [name=title]').fill(title);target.get_by_role('button',name='Guardar tarea',exact=True).click()
 tasks(page);network=False;edit(page,'Trabajo local');page.locator('#task-form').wait_for(state='hidden')
 expect(page.locator('#sync-notice')).to_contain_text('pendientes de sincronizar');assert pending(page)['state']['tasks'][0]['title']=='Trabajo local';assert remote['state']['tasks'][0]['title']=='Original'
 # Reload with an expired session and no network still opens the account-scoped queue.
 page.evaluate("const k='planner-auth:https://fixture.supabase.co';const s=JSON.parse(localStorage.getItem(k));s.expires_at=0;localStorage.setItem(k,JSON.stringify(s))")
 page.reload();page.get_by_role('heading',name='Tu día, con intención.').wait_for();tasks(page);expect(page.locator('#task-results')).to_contain_text('Trabajo local')
 # A stale tab cannot replace a newer queue.
 other=context.new_page();other.goto(BASE);other.get_by_role('heading',name='Tu día, con intención.').wait_for();tasks(other)
 edit(page,'Trabajo local nuevo');page.locator('#task-form').wait_for(state='hidden')
 edit(other,'Cambio desde pestaña atrasada');expect(other.locator('#toast')).to_contain_text('Otra pestaña');assert other.locator('dialog').evaluate('(d)=>d.open');other.get_by_role('button',name='Cancelar',exact=True).click()
 assert pending(page)['state']['tasks'][0]['title']=='Trabajo local nuevo'
 # Independent cloud field is retained when reconnecting.
 remote['state']['tasks'][0]['priority']=3;remote['revision']+=1;network=True
 page.evaluate("window.dispatchEvent(new Event('online'))")
 expect(page.locator('#sync-notice')).not_to_contain_text('pendientes de sincronizar',timeout=15000)
 assert remote['state']['tasks'][0]['title']=='Trabajo local nuevo';assert remote['state']['tasks'][0]['priority']==3;assert pending(page) is None
 # Concurrent edits to one field require explicit review; another cloud update invalidates stale choices.
 network=False;edit(page,'Título del dispositivo');page.locator('#task-form').wait_for(state='hidden')
 remote['state']['tasks'][0]['title']='Título nube';remote['revision']+=1;network=True;page.evaluate("window.dispatchEvent(new Event('online'))")
 page.get_by_role('button',name='Revisar cambios',exact=True).wait_for();page.get_by_role('button',name='Revisar cambios',exact=True).click()
 page.locator('dialog [name=choice0]').select_option('local');remote['state']['tasks'][0]['title']='Título nube más reciente';remote['revision']+=1
 page.get_by_role('button',name='Guardar resolución',exact=True).click();expect(page.locator('#toast')).to_contain_text('Vuelve a revisar');page.locator('dialog').wait_for(state='hidden')
 page.get_by_role('button',name='Revisar cambios',exact=True).click();page.locator('dialog [name=choice0]').select_option('local');page.get_by_role('button',name='Guardar resolución',exact=True).click();page.locator('dialog').wait_for(state='hidden');assert remote['state']['tasks'][0]['title']=='Título del dispositivo';assert pending(page) is None
 # Logout offers a backup and requires an explicit discard when unsynchronized.
 network=False;edit(page,'Último cambio sin red');page.locator('#task-form').wait_for(state='hidden');page.locator('.nav [data-view=settings]').click();page.get_by_role('button',name='Cerrar sesión',exact=True).click()
 page.get_by_role('heading',name='Hay cambios sin sincronizar',exact=True).wait_for();page.get_by_role('button',name='Volver',exact=True).click();assert pending(page)
 page.get_by_role('button',name='Cerrar sesión',exact=True).click()
 with page.expect_download() as downloaded:page.get_by_role('button',name='Descargar copia pendiente',exact=True).click()
 assert 'Último cambio sin red' in Path(downloaded.value.path()).read_text()
 page.get_by_role('button',name='Borrar cambios locales y cerrar sesión',exact=True).click();page.locator('#account-form').wait_for();assert pending(page) is None
 assert page.evaluate("async()=> (await import('/offline.js')).readSnapshot('A')") is None
 # A browser that blocks IndexedDB still permits online use and logout.
 network=True;blocked=browser.new_context(service_workers='block')
 blocked.route(BASE+'/**',assets);blocked.route('**/config.js',lambda r:r.fulfill(body=f"export default {{mode:'supabase',url:'{API}',key:'sb_publishable_fixture'}};",content_type='application/javascript'));blocked.route(API+'/auth/v1/**',auth);blocked.route(API+'/rest/v1/**',rest)
 blocked.add_init_script("localStorage.setItem('planner-auth:https://fixture.supabase.co',JSON.stringify(%s));indexedDB.open=()=>{throw new DOMException('Fixture storage blocked','SecurityError')}"%json.dumps(session))
 limited=blocked.new_page();limited.on('pageerror',lambda error:errors.append(str(error)));limited.goto(BASE);limited.get_by_role('heading',name='Tu día, con intención.').wait_for()
 limited.get_by_role('button',name='Nueva tarea',exact=True).click();limited.locator('#task-form [name=title]').fill('Guardado con copia local bloqueada');limited.get_by_role('button',name='Guardar tarea',exact=True).click();limited.locator('#task-form').wait_for(state='hidden');assert any(t['title']=='Guardado con copia local bloqueada' for t in remote['state']['tasks'])
 network=False;limited.get_by_role('button',name='Nueva tarea',exact=True).click();limited.locator('#task-form [name=title]').fill('No anunciar un guardado inexistente');limited.get_by_role('button',name='Guardar tarea',exact=True).click();expect(limited.locator('#toast')).to_contain_text('no permite guardar');assert limited.locator('dialog').evaluate('(d)=>d.open');assert not any(t['title']=='No anunciar un guardado inexistente' for t in remote['state']['tasks'])
 limited.get_by_role('button',name='Cancelar',exact=True).click();network=True;limited.locator('.nav [data-view=settings]').click();limited.get_by_role('button',name='Cerrar sesión',exact=True).click();limited.locator('#account-form').wait_for();blocked.close()
 assert not errors,errors
 browser.close()
print('Offline OK: durable reload with expired session, account-scoped queue, stale-tab protection, independent merge, explicit conflicts, stale-resolution rejection, backup and logout cleanup. Synthetic data only.')
