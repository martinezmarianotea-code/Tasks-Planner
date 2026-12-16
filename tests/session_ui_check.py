"""Delayed responses and cross-tab logout, with entirely mocked accounts."""
from browser_runtime import chromium_path
from pathlib import Path
from urllib.parse import urlsplit
import copy,json,mimetypes,os,time
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];BASE='https://tasks-planner-two.vercel.app'
initial=json.loads((ROOT/'web/initial.js').read_text().removeprefix('export default ').strip().rstrip(';'))
users={label:copy.deepcopy(initial) for label in ['A','B']}
for label,state in users.items():state['tasks']=[{'id':'task-'+label,'title':'Tarea privada '+label,'project':'personal','duration':30,'priority':2,'subtasks':[],'done':False}]
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path=chromium_path(p))
 context=browser.new_context(service_workers='block')
 def assets(route):
  file=ROOT/'web'/(urlsplit(route.request.url).path.lstrip('/') or 'index.html')
  if file.is_file():route.fulfill(body=file.read_bytes(),content_type=mimetypes.guess_type(str(file))[0] or 'application/octet-stream')
  else:route.abort()
 context.route(BASE+'/**',assets)
 context.route('**/config.js',lambda r:r.fulfill(body="export default {mode:'supabase',url:'https://fixture.supabase.co',key:'sb_publishable_fixture'};",content_type='application/javascript'))
 holdLogout=False;logoutPending=[];pendingDeletes=[]
 def auth(route):
  if '/logout' in route.request.url:
   if holdLogout:logoutPending.append(route)
   else:route.fulfill(json={})
   return
  label='A' if route.request.post_data_json.get('email','').startswith('a@') else 'B'
  route.fulfill(json={'access_token':'token-'+label,'refresh_token':'refresh-'+label,'expires_at':int(time.time())+3600,'user':{'id':label,'email':label.lower()+'@example.invalid'}})
 context.route('**/auth/v1/**',auth)
 pending=[];hold=False
 def rest(route):
  if '/rpc/planner_delete_own_account' in route.request.url:pendingDeletes.append(route);return
  if '/rpc/planner_role' in route.request.url:route.fulfill(json='member');return
  if '/rpc/planner_service_status' in route.request.url:route.fulfill(json={'maintenance':False,'message':''});return
  label=route.request.headers.get('authorization','').removeprefix('Bearer token-')
  assert label in users
  if hold and label=='A':pending.append(route);return
  route.fulfill(json=[{'revision':0,'body':users[label]}])
 context.route('**/rest/v1/**',rest)
 page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 def login(target,label):
  target.locator('[name=email]').fill(label.lower()+'@example.invalid');target.locator('[name=password]').fill('FixturePassword!2026')
  target.get_by_role('button',name='Iniciar sesión',exact=True).click();target.get_by_role('heading',name='Tu día, con intención.').wait_for()
 page.goto(BASE);login(page,'A');hold=True
 page.get_by_role('button',name='Actualizar',exact=True).click()
 for _ in range(50):
  if pending:break
  page.wait_for_timeout(20)
 assert len(pending)>=1
 page.locator('[data-view=settings]').click();page.get_by_role('button',name='Cerrar sesión',exact=True).click()
 page.locator('#account-form').wait_for();login(page,'B')
 hold=False
 for route in pending:route.fulfill(json=[{'revision':10,'body':users['A']}])
 page.locator('[data-view=tasks]').click();page.get_by_role('heading',name='Tarea privada B',exact=True).wait_for()
 expect(page.locator('#task-results')).not_to_contain_text('Tarea privada A')
 cache=page.evaluate("JSON.parse(localStorage.getItem('planner-cache:B'))")
 assert cache['state']['tasks'][0]['title']=='Tarea privada B'
 assert page.evaluate("localStorage.getItem('planner-cache:A')") is None
 # Logging out in one tab immediately removes the private view in the other.
 other=context.new_page();other.goto(BASE);other.get_by_role('heading',name='Tu día, con intención.').wait_for()
 # A delayed logout from B must never erase a newer A session.
 holdLogout=True;page.locator('[data-view=settings]').click();page.get_by_role('button',name='Cerrar sesión',exact=True).click()
 for _ in range(100):
  if logoutPending:break
  page.wait_for_timeout(20)
 assert logoutPending
 other.evaluate("localStorage.setItem('planner-auth:https://fixture.supabase.co',JSON.stringify({access_token:'token-A',refresh_token:'refresh-A',expires_at:Date.now()/1000+3600,user:{id:'A',email:'a@example.invalid'}}))")
 page.locator('.nav [data-view=tasks]').click();page.get_by_role('heading',name='Tarea privada A',exact=True).wait_for()
 for route in logoutPending:route.fulfill(json={})
 assert page.evaluate("JSON.parse(localStorage.getItem('planner-auth:https://fixture.supabase.co')).user.id")=='A'
 holdLogout=False;other.reload();other.get_by_role('heading',name='Tu día, con intención.').wait_for()
 # A deletion response from A must not sign the new B identity out.
 page.locator('.person').click();page.get_by_role('button',name='Eliminar mi cuenta',exact=True).click();page.locator('dialog [name=password]').fill('FixturePassword!2026');page.locator('dialog [name=confirmation]').fill('ELIMINAR');page.get_by_role('button',name='Eliminar definitivamente',exact=True).click()
 for _ in range(100):
  if pendingDeletes:break
  page.wait_for_timeout(20)
 assert pendingDeletes
 other.evaluate("localStorage.setItem('planner-auth:https://fixture.supabase.co',JSON.stringify({access_token:'token-B',refresh_token:'refresh-B',expires_at:Date.now()/1000+3600,user:{id:'B',email:'b@example.invalid'}}))")
 page.locator('.nav [data-view=tasks]').click();page.get_by_role('heading',name='Tarea privada B',exact=True).wait_for()
 for route in pendingDeletes:route.fulfill(json=None)
 assert page.evaluate("JSON.parse(localStorage.getItem('planner-auth:https://fixture.supabase.co')).user.id")=='B'
 other.reload();other.get_by_role('heading',name='Tu día, con intención.').wait_for()
 page.locator('[data-view=settings]').click();page.get_by_role('button',name='Cerrar sesión',exact=True).click()
 other.locator('#account-form').wait_for();expect(other.locator('#app')).not_to_contain_text('Tarea privada B')
 assert not errors,errors
 browser.close()
print('OK: stale account A response cannot overwrite B or its cache; cross-tab logout clears private views. Mock accounts only.')
