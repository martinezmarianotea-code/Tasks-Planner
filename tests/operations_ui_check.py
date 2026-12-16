"""Public account/support/admin UI with mocked identities and server permissions."""
from browser_runtime import chromium_path
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import re,copy,json,mimetypes,time
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];BASE='https://tasks-planner-two.vercel.app';API='https://fixture.supabase.co'
OUT=Path('/tmp/tasks-planner-operations');OUT.mkdir(exist_ok=True)
initial=json.loads((ROOT/'web/initial.js').read_text().removeprefix('export default ').strip().rstrip(';'))
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path=chromium_path(p))
 context=browser.new_context(viewport={'width':1440,'height':1000},service_workers='block')
 user={'id':'A','email':'a@example.invalid','user_metadata':{'display_name':'Alias','role':'owner'}};role='member';maintenance=False;plan=copy.deepcopy(initial);revision=0;reauths=[];deletions=[];tickets=[];messages=[];audits=[]
 def assets(route):
  file=ROOT/'web'/(urlsplit(route.request.url).path.lstrip('/') or 'index.html')
  if file.is_file():route.fulfill(body=file.read_bytes(),content_type=mimetypes.guess_type(str(file))[0] or 'application/octet-stream')
  else:route.abort()
 context.route(BASE+'/**',assets)
 context.route('**/config.js',lambda route:route.fulfill(body=f"export default {{mode:'supabase',url:'{API}',key:'sb_publishable_fixture'}};",content_type='application/javascript'))
 session={'access_token':'fixture-token','refresh_token':'fixture-refresh','expires_at':int(time.time())+3600,'user':user}
 context.add_init_script('if(!sessionStorage.getItem("session-seeded")){localStorage.setItem("planner-auth:'+API+'",'+json.dumps(json.dumps(session))+');sessionStorage.setItem("session-seeded","1")}')
 def auth(route):
  nonlocal_user=route.request.post_data_json if route.request.method in ('POST','PUT') and route.request.post_data else {}
  if '/logout' in route.request.url:route.fulfill(json={});return
  if '/token?' in route.request.url:
   if nonlocal_user.get('password')=='incorrecta':route.fulfill(status=400,json={'error_description':'Invalid login credentials'});return
   reauths.append(True);route.fulfill(json={**session,'user':user});return
  if route.request.method=='PUT':
   if 'data' in nonlocal_user:user['user_metadata'].update(nonlocal_user['data'])
   if 'email' in nonlocal_user:user['new_email']=nonlocal_user['email']
   route.fulfill(json=user);return
  route.fulfill(json=user)
 context.route('**/auth/v1/**',auth)
 def rest(route):
  nonlocal_vars=None
  global role,maintenance,plan,revision
  parsed=urlsplit(route.request.url);path=parsed.path.rsplit('/',1)[-1];body=route.request.post_data_json if route.request.method=='POST' else {};params=parse_qs(parsed.query)
  if path=='planner_role':route.fulfill(json=role)
  elif path=='planner_service_status':route.fulfill(json={'maintenance':maintenance,'message':'Prueba de mantenimiento' if maintenance else ''})
  elif path=='planner_states':route.fulfill(json=[{'revision':revision,'body':plan}])
  elif path=='save_planner_state':
   if maintenance and role not in ('admin','owner'):route.fulfill(status=503,json={'message':'Mantenimiento'});return
   plan=body['new_body'];revision+=1;route.fulfill(json={'revision':revision})
  elif path=='support_tickets':
   rows=[t for t in tickets if t['user_id']=='A' or role in ('support','admin','owner')]
   if 'id' in params:rows=[t for t in rows if t['id']==params['id'][0].removeprefix('eq.')]
   if 'user_id' in params:rows=[t for t in rows if t['user_id']==params['user_id'][0].removeprefix('eq.')]
   if 'status' in params:rows=[t for t in rows if t['status']==params['status'][0].removeprefix('eq.')]
   route.fulfill(json=rows)
  elif path=='support_messages':route.fulfill(json=[m for m in messages if m['ticket_id']==params['ticket_id'][0].removeprefix('eq.')])
  elif path=='planner_create_ticket':
   ticket={'id':'ticket-1','user_id':'A','subject':body['ticket_subject'],'category':body['ticket_category'],'status':'open','priority':'normal','assigned_to':None,'created_at':'2026-10-30T12:00:00Z','updated_at':'2026-10-30T12:00:00Z'};tickets.append(ticket)
   messages.append({'id':'message-1','ticket_id':ticket['id'],'author_id':'A','author_role':role,'body':body['message_body'],'created_at':ticket['created_at']});route.fulfill(json=ticket['id'])
  elif path=='planner_reply_ticket':
   messages.append({'id':'message-'+str(len(messages)+1),'ticket_id':body['request_id'],'author_id':'A','author_role':role,'body':body['message_body'],'created_at':'2026-10-30T12:01:00Z'});route.fulfill(json=messages[-1]['id'])
  elif path=='planner_update_ticket':
   ticket=next(t for t in tickets if t['id']==body['request_id']);ticket['status']=body['new_status'];ticket['priority']=body.get('new_priority',ticket['priority']);route.fulfill(json=None)
  elif path=='planner_admin_overview':route.fulfill(json={'accounts':2,'active_last_7_days':1,'plans':1,'open_tickets':1,'state_bytes':1234})
  elif path=='planner_admin_accounts':route.fulfill(json=[{'id':'A','email':user['email'],'display_name':'Alias','role':role,'created_at':'2026-10-30T12:00:00Z','last_sign_in_at':None},{'id':'B','email':'b@example.invalid','display_name':'Otra cuenta','role':'member','created_at':'2026-10-30T12:00:00Z','last_sign_in_at':None}])
  elif path=='planner_assign_role':audits.append(body);route.fulfill(json=None)
  elif path=='planner_admin_audit':route.fulfill(json=[{'id':1,'actor_id':'A','action':'role.change','target_id':'B','details':{'to':'support'},'created_at':'2026-10-30T12:00:00Z'}])
  elif path=='planner_set_maintenance':maintenance=body['enabled'];route.fulfill(json=None)
  elif path=='planner_delete_own_account':deletions.append(body);assert reauths and body=={'confirmation':'ELIMINAR'};route.fulfill(json=None)
  else:raise AssertionError('Unexpected fixture endpoint: '+path)
 context.route('**/rest/v1/**',rest)
 page=context.new_page();errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
 page.goto(BASE);page.get_by_role('heading',name='Tu día, con intención.').wait_for()
 # User metadata claiming owner is ignored by the permissions UI.
 assert page.locator('[data-view=admin]').count()==0
 page.locator('.person').click();page.locator('#profile-form').wait_for()
 page.locator('#profile-form [name=display_name]').fill('Alias <img>');page.get_by_role('button',name='Guardar perfil',exact=True).click()
 expect(page.locator('#profile-form [data-feedback]')).to_contain_text('Perfil actualizado')
 expect(page.locator('#identity-name')).to_have_text('Alias <img>');assert page.locator('#identity-name img').count()==0
 form=page.locator('#change-password-form');form.locator('[name=current]').fill('incorrecta');form.locator('[name=password]').fill('UnaClaveLarga!2026');form.locator('[name=confirm]').fill('UnaClaveLarga!2026')
 page.get_by_role('button',name='Cambiar contraseña',exact=True).click();expect(form.locator('[data-feedback]')).to_contain_text('no es correcta')
 form.locator('[name=current]').fill('Anterior!Clave2026');page.get_by_role('button',name='Cambiar contraseña',exact=True).click();expect(form.locator('[data-feedback]')).to_contain_text('Contraseña actualizada')
 email_form=page.locator('#change-email-form');email_form.locator('[name=email]').fill('new@example.invalid');email_form.locator('[name=password]').fill('incorrecta')
 page.get_by_role('button',name='Solicitar cambio de correo',exact=True).click();expect(email_form.locator('[data-feedback]')).to_contain_text('no es correcta');assert not user.get('new_email')
 email_form.locator('[name=password]').fill('Anterior!Clave2026');page.get_by_role('button',name='Solicitar cambio de correo',exact=True).click();expect(email_form.locator('[data-feedback]')).to_contain_text('confirma ambos enlaces');assert user['email']=='a@example.invalid' and user['new_email']=='new@example.invalid'
 page.get_by_role('button',name='Actualizar datos de cuenta',exact=True).click();expect(page.locator('.account-layout')).to_contain_text('Cambio pendiente: new@example.invalid')
 for width in [320,390,768,1440]:
  page.set_viewport_size({'width':width,'height':900});assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
 page.set_viewport_size({'width':1440,'height':1000});page.screenshot(path=str(OUT/'account.png'),full_page=True)
 page.get_by_role('button',name='Mis solicitudes de soporte',exact=True).click();page.get_by_role('button',name='Nueva solicitud',exact=True).click()
 page.locator('#new-ticket-form [name=subject]').fill('Problema <script>');page.locator('#new-ticket-form [name=body]').fill('Texto <img src=x onerror=alert(1)>')
 page.get_by_role('button',name='Crear solicitud',exact=True).click();page.locator('#ticket-title').wait_for();assert page.locator('.ticket-messages img').count()==0
 page.locator('#ticket-reply [name=body]').fill('Información adicional');page.get_by_role('button',name='Enviar respuesta',exact=True).click();expect(page.locator('.ticket-message')).to_have_count(2)
 page.get_by_role('button',name='Cerrar solicitud',exact=True).click();page.get_by_role('button',name='Reabrir solicitud',exact=True).wait_for()
 page.get_by_role('button',name='Reabrir solicitud',exact=True).click();page.locator('#ticket-reply').wait_for();page.get_by_role('button',name='Cerrar ventana',exact=True).click()
 # Roles returned by the trusted endpoint expose the appropriate tools.
 role='support';page.reload();page.wait_for_function("document.querySelector('[data-view=\"support-team\"]')!==null")
 assert page.locator('[data-view=admin]').count()==0;page.get_by_label('Menú de cuenta',exact=True).click();page.get_by_role('button',name='Mesa de soporte',exact=True).click();page.locator('.ticket-row').wait_for()
 page.locator('.ticket-row').click();page.locator('#ticket-status-form [name=priority]').select_option('high');page.get_by_role('button',name='Actualizar seguimiento',exact=True).click();page.get_by_role('button',name='Cerrar ventana',exact=True).click()
 role='owner';page.reload();page.wait_for_function("document.querySelector('[data-view=admin]')!==null")
 page.get_by_label('Menú de cuenta',exact=True).click();page.get_by_role('button',name='Administración',exact=True).click();page.locator('.admin-metrics').wait_for()
 for width in [320,390,768,1440]:
  page.set_viewport_size({'width':width,'height':900})
  for label,selector in [('Resumen','.admin-metrics'),('Cuentas y roles','.admin-account-list'),('Registro de acciones','.audit-list'),('Mantenimiento','#maintenance-form')]:
   page.get_by_role('button',name=label,exact=True).click();page.locator(selector).wait_for();assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),(width,label)
 page.set_viewport_size({'width':1440,'height':1000});page.screenshot(path=str(OUT/'admin.png'),full_page=True)
 page.get_by_role('button',name='Cuentas y roles',exact=True).click();page.locator('[data-role-user=B]').wait_for();page.locator('[data-role-user=B]').select_option('support');page.get_by_role('button',name='Confirmar cambio',exact=True).click();page.locator('dialog').wait_for(state='hidden');assert audits[-1]['target_user']=='B'
 page.get_by_role('button',name='Registro de acciones',exact=True).click();page.locator('.audit-list article').wait_for();assert 'Cambio de rol' in page.locator('.audit-list').inner_text()
 page.get_by_role('button',name='Mantenimiento',exact=True).click();page.locator('#maintenance-form').wait_for();page.locator('#maintenance-form [name=enabled]').check();page.get_by_role('button',name='Guardar estado del servicio',exact=True).click();page.locator('.service-banner').wait_for();assert maintenance
 # In member mode the same maintenance setting prevents a save and preserves its draft.
 role='member';page.reload();page.locator('.service-banner').wait_for();page.get_by_role('button',name='Nueva tarea',exact=True).click();page.locator('#task-form [name=title]').fill('Borrador de mantenimiento');page.get_by_role('button',name='Guardar tarea',exact=True).click()
 expect(page.locator('#toast')).to_contain_text('mantenimiento');assert page.locator('dialog').evaluate('(element)=>element.open');assert not plan['tasks'];page.get_by_role('button',name='Cancelar',exact=True).click()
 maintenance=False;page.reload();page.get_by_role('heading',name='Tu día, con intención.').wait_for()
 # Quota failure in an optional device cache must not roll back a successful server save.
 page.evaluate("""() => {const original=Storage.prototype.setItem;Storage.prototype.setItem=function(key,value){if(key.startsWith('planner-cache:'))throw new DOMException('Fixture quota','QuotaExceededError');return original.call(this,key,value)}}""")
 page.locator('.nav [data-view=tasks]').click();page.get_by_role('button',name='Nueva tarea',exact=True).click();page.locator('#task-form [name=title]').fill('Guardado sin caché local');page.get_by_role('button',name='Guardar tarea',exact=True).click();page.locator('#task-form').wait_for(state='hidden')
 page.get_by_role('heading',name='Guardado sin caché local',exact=True).wait_for();assert len(plan['tasks'])==1
 page.locator('.person').click();page.get_by_role('button',name='Eliminar mi cuenta',exact=True).click();page.locator('dialog [name=password]').fill('Anterior!Clave2026');page.locator('dialog [name=confirmation]').fill('ELIMINAR');page.get_by_role('button',name='Eliminar definitivamente',exact=True).click();page.locator('#account-form').wait_for();assert len(deletions)==1
 assert page.evaluate("localStorage.getItem('planner-cache:A')") is None
 for path in ['help.html','privacy.html','about.html']:
  page.goto(BASE+'/'+path);page.set_viewport_size({'width':320,'height':800});assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),path
 assert not re.search(r'\b(?:JSON|ICS|RPC|SQL|JWT|UID)\b',page.locator('body').inner_text()),'Technical words visible in product UI'
 assert not errors,errors
 browser.close()
print('Operations UI OK: independent account, metadata spoof rejected, profile/password, support conversation, role tools, maintenance, account deletion and public help. Fixtures only.')
