"""Verifica aislamiento real; crea y retira únicamente dos usuarios de prueba propios."""
from browser_runtime import chromium_path
import json,secrets,sys,shlex
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
env={}
for line in (ROOT/'.env').read_text().splitlines():
 if '=' in line and not line.startswith('#'):
  k,v=line.split('=',1);env[k]=v
url=env['SUPABASE_URL'];public=env['SUPABASE_PUBLISHABLE_KEY']
def call(url,method='GET',body=None,headers=None):
 req=Request(url,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json',**(headers or {})},method=method)
 try:
  with urlopen(req,timeout=30) as r:
   raw=r.read();return r.status,json.loads(raw) if raw else None
 except HTTPError as e:
  try:return e.code,json.loads(e.read())
  except:return e.code,None
code,keys=call('https://api.supabase.com/v1/projects/'+env['SUPABASE_PROJECT_REF']+'/api-keys?reveal=true',headers={'Authorization':'Bearer '+env['SUPABASE_ACCESS_TOKEN']})
assert code==200,'No se pudieron consultar claves administrativas'
admin=next(k['api_key'] for k in keys if k.get('name')=='service_role')
admin_headers={'apikey':admin,'Authorization':'Bearer '+admin}
created=[]
try:
 sessions=[]
 for i in range(2):
  email='planner-test-'+secrets.token_hex(8)+'@example.invalid';password='Aa1!'+secrets.token_urlsafe(30)
  code,user=call(url+'/auth/v1/admin/users','POST',{'email':email,'password':password,'email_confirm':True},admin_headers)
  assert code in (200,201),'No se pudo crear usuario temporal'
  created.append(user['id'])
  code,session=call(url+'/auth/v1/token?grant_type=password','POST',{'email':email,'password':password},{'apikey':public})
  assert code==200,'Inicio de sesión fallido'
  sessions.append({'headers':{'apikey':public,'Authorization':'Bearer '+session['access_token']},'id':user['id'],'email':email,'password':password})
 body={'tasks':[],'projects':[],'logs':[],'settings':{},'events':[],'notes':[{'id':'fixture-note','title':'Nota temporal','body':'Prueba de aislamiento'}],'reminderStatus':{},'schemaVersion':2}
 a,b=sessions
 code,data=call(url+'/rest/v1/rpc/save_planner_state','POST',{'expected_revision':-1,'new_body':body},a['headers']);assert code==200 and data['revision']==0,'Primer guardado'
 code,rows=call(url+'/rest/v1/planner_states?select=revision,body',headers=a['headers']);assert code==200 and len(rows)==1 and rows[0]['body']['notes'][0]['id']=='fixture-note','Lectura propia con campos nuevos'
 code,rows=call(url+'/rest/v1/planner_states?select=revision,body&user_id=eq.'+a['id'],headers=b['headers']);assert code==200 and rows==[],'Aislamiento de lectura entre cuentas'
 code,rows=call(url+'/rest/v1/planner_states?user_id=eq.'+a['id'],'PATCH',{'body':body},{**b['headers'],'Prefer':'return=representation'});assert code in (401,403) or (code==200 and rows==[]),'Aislamiento de escritura'
 code,data=call(url+'/rest/v1/rpc/save_planner_state','POST',{'expected_revision':0,'new_body':body},a['headers']);assert code==200 and data['revision']==1,'Avance de revisión'
 code,data=call(url+'/rest/v1/rpc/save_planner_state','POST',{'expected_revision':0,'new_body':body},a['headers']);assert code==409,'Detección de cambios simultáneos'
 code,_=call(url+'/rest/v1/planner_states?select=body',headers={'apikey':public});assert code in (401,403),'Sin lectura anónima'
 print('Supabase: login, persistencia, aislamiento de lectura/escritura, concurrencia y bloqueo anónimo OK.')
 # Browser: comprobar el login publicado, sin modificar documentos personales.
 from playwright.sync_api import sync_playwright
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,executable_path=chromium_path(p))
  page=browser.new_page(viewport={'width':1280,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto('https://tasks-planner-two.vercel.app',wait_until='networkidle')
  page.locator('[name=email]').fill(b['email']);page.locator('[name=password]').fill(b['password']);page.get_by_role('button',name='Iniciar sesión',exact=True).click();page.get_by_role('heading',name='Tu día, con intención.').wait_for()
  page.get_by_role('button',name='Nueva tarea').click();page.locator('[name=title]').fill('Verificación temporal de sincronización');page.locator('[name=tags]').fill('Integración, Temporal');page.get_by_role('button',name='Guardar tarea').click()
  page.get_by_role('button',name='Mis tareas',exact=False).click();page.get_by_role('heading',name='Verificación temporal de sincronización').wait_for()
  other=browser.new_page();other.goto('https://tasks-planner-two.vercel.app');other.locator('[name=email]').fill(b['email']);other.locator('[name=password]').fill(b['password']);other.get_by_role('button',name='Iniciar sesión',exact=True).click();other.get_by_role('heading',name='Tu día, con intención.').wait_for();other.get_by_role('button',name='Mis tareas',exact=False).click();other.get_by_role('heading',name='Verificación temporal de sincronización').wait_for()
  # New calendar and notes are saved only in the disposable account.
  page.locator('.nav [data-view=calendar]').click();page.get_by_role('button',name='Nuevo evento',exact=True).click()
  page.locator('#event-form [name=title]').fill('Evento temporal de integración')
  page.locator('#event-form [name=remind]').select_option('15');page.locator('#event-form [name=extraReminders]').select_option(['60']);page.locator('#event-form [name=timeZone]').select_option('America/Mexico_City');page.locator('#event-form [name=bufferBefore]').fill('10')
  page.get_by_role('button',name='Guardar evento',exact=True).click();page.locator('#event-form').wait_for(state='hidden')
  page.locator('.selected-day').get_by_role('button',name='Evento: Evento temporal de integración',exact=True).wait_for()
  other.reload();other.locator('.nav [data-view=calendar]').click();other.locator('.selected-day').get_by_role('button',name='Evento: Evento temporal de integración',exact=True).wait_for()
  page.locator('[data-view=library]').click();page.get_by_role('button',name='Nueva nota',exact=True).click()
  page.locator('#note-form [name=title]').fill('Nota temporal de integración');page.locator('#note-form [name=body]').fill('Solo datos sintéticos.')
  page.get_by_role('button',name='Guardar nota',exact=True).click();page.locator('#note-form').wait_for(state='hidden')
  code,rows=call(url+'/rest/v1/planner_states?select=body',headers=b['headers']);assert code==200 and rows[0]['body']['events'] and rows[0]['body']['notes'],'Calendario y notas persistidos'
  assert rows[0]['body']['tasks'][0]['tags']==['Integración','Temporal'],'Etiquetas persistidas';assert rows[0]['body']['events'][0]['reminders']==[15,60] and rows[0]['body']['events'][0]['timeZone']=='America/Mexico_City','Zona y avisos persistidos'
  assert not errors,'Errores JS en producción'
  browser.close()
 print('Vercel: login, tarea, evento, nota y misma cuenta en dos sesiones OK.')
finally:
 for user in created:
  code,_=call(url+'/auth/v1/admin/users/'+user,'DELETE',headers=admin_headers)
  if code not in (200,204):raise RuntimeError('No se pudo retirar un usuario de prueba: '+user)
 print('Usuarios temporales y sus registros retirados.')
