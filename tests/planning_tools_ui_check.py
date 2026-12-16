"""Calendar, reminders, notes and backups with isolated synthetic responses only."""
from browser_runtime import chromium_path
from pathlib import Path
from urllib.parse import urlsplit
import re,copy,json,mimetypes,os
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1];BASE='https://tasks-planner-two.vercel.app'
OUT=Path('/tmp/tasks-planner-calendar');OUT.mkdir(exist_ok=True)
initial={'projects':[{'id':'p','name':'Proyecto de prueba','active':True,'color':'#5145cd'}], 'tasks':[], 'logs':[], 'settings':{'start':'08:00','end':'22:00','focus':40,'rest':10,'sleepDelay':10,'sleepHours':8,'notice':10,'repeat':5},'timer':None,'sleep':None,'away':None}
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path=chromium_path(p))
 context=browser.new_context(viewport={'width':1440,'height':1000},timezone_id='America/Mexico_City',locale='es-MX',service_workers='block',accept_downloads=True)
 def assets(route):
  file=ROOT/'web'/(urlsplit(route.request.url).path.lstrip('/') or 'index.html')
  if file.is_file():route.fulfill(body=file.read_bytes(),content_type=mimetypes.guess_type(str(file))[0] or 'application/octet-stream')
  else:route.abort()
 context.route(BASE+'/**',assets)
 context.route('**/config.js',lambda r:r.fulfill(body="export default {mode:'local'};",content_type='application/javascript'))
 current={'state':copy.deepcopy(initial),'revision':1};fail=[]
 def api(route):
  if route.request.method=='POST':
   if fail:fail.pop();route.fulfill(status=409,json={'error':'Conflicto de prueba'});return
   current.update(route.request.post_data_json);current['revision']+=1;route.fulfill(json={'revision':current['revision']})
  else:route.fulfill(json=current)
 context.route('**/api/state',api)
 context.add_init_script("""localStorage.setItem('planner-key','calendar-fixture');window.__notices=[];
 Object.defineProperty(window,'Notification',{value:class {static permission='granted';static requestPermission(){return Promise.resolve('granted')}}});
 Object.defineProperty(navigator,'serviceWorker',{value:{register:()=>Promise.resolve({}),ready:Promise.resolve({showNotification:(title,opts)=>{window.__notices.push({title,...opts});return Promise.resolve()}})}});
 """)
 page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.clock.install(time=__import__('datetime').datetime.fromisoformat('2026-10-30T15:00:00+00:00'))
 page.goto(BASE);page.get_by_role('heading',name='Tu día, con intención.').wait_for()
 # Recover a task draft after reload, then save tags and dependencies.
 page.get_by_role('button',name='Nueva tarea',exact=True).click()
 page.locator('#task-form [name=title]').fill('Preparar informe')
 page.locator('#task-form [name=notes]').fill('Borrador persistente')
 page.locator('#task-form [name=tags]').fill('Trabajo, Casa')
 page.get_by_role('button',name='Cancelar',exact=True).click();page.reload()
 page.get_by_role('button',name='Nueva tarea',exact=True).click()
 page.get_by_role('button',name='Recuperar borrador',exact=True).click()
 assert page.locator('#task-form [name=title]').input_value()=='Preparar informe'
 page.get_by_role('button',name='Guardar tarea',exact=True).click();page.locator('#task-form').wait_for(state='hidden')
 first=current['state']['tasks'][0]['id'];assert current['state']['tasks'][0]['tags']==['Trabajo','Casa']
 page.get_by_role('button',name='Nueva tarea',exact=True).click();page.locator('#task-form [name=title]').fill('Enviar informe')
 page.locator('#task-form [name=dependencies]').select_option([first]);page.get_by_role('button',name='Guardar tarea',exact=True).click();page.locator('#task-form').wait_for(state='hidden')
 page.locator('.nav [data-view=tasks]').click();page.locator('#task-filter').select_option('blocked')
 assert page.locator('#task-results .task-info h3').all_text_contents()==['Enviar informe']
 page.get_by_role('button',name='Guardar estos filtros',exact=True).click();page.locator('dialog [name=name]').fill('Bloqueadas')
 page.get_by_role('button',name='Guardar vista',exact=True).click();page.locator('dialog').wait_for(state='hidden')
 page.locator('#task-filter').select_option('all');page.locator('#saved-task-view').select_option(label='Bloqueadas')
 assert page.locator('#task-filter').input_value()=='blocked'
 page.locator('#task-filter').select_option('all');page.get_by_role('button',name='Seleccionar visibles',exact=True).click()
 page.get_by_role('button',name='Acciones sobre selección',exact=True).click();page.get_by_role('button',name='Aplicar a 2 tareas',exact=True).click();page.locator('dialog').wait_for(state='hidden')
 assert all(t['archived'] for t in current['state']['tasks'])
 page.get_by_role('button',name='Deshacer última acción',exact=True).click();expect(page.locator('#toast')).to_contain_text('Acción deshecha');assert not any(t['archived'] for t in current['state']['tasks'])
 # Cycle prevention keeps the form open and preserves data.
 page.locator('[data-action=edit][data-id="'+first+'"]').click();second=current['state']['tasks'][1]['id']
 page.locator('#task-form [name=dependencies]').select_option([second]);page.get_by_role('button',name='Guardar tarea',exact=True).click()
 expect(page.locator('#toast')).to_contain_text('ciclo');assert page.locator('dialog').evaluate('(e)=>e.open');page.get_by_role('button',name='Cancelar',exact=True).click()
 # Calendar: multiple alarms, time zone, template, detached occurrence.
 page.locator('.nav [data-view=calendar]').click();page.get_by_role('button',name='Nuevo evento',exact=True).click()
 for name,value in {'title':'Reunión semanal','date':'2026-10-30','endDate':'2026-10-30','start':'09:00','end':'10:00','bufferBefore':'15','bufferAfter':'10'}.items():page.locator('#event-form [name='+name+']').fill(value)
 page.locator('#event-form [name=timeZone]').select_option('America/Mexico_City');page.locator('#event-form [name=repeat]').select_option('weekly');page.locator('#event-form [name=extraReminders]').select_option(['5','60'])
 page.get_by_role('button',name='Guardar como plantilla',exact=True).click();expect(page.locator('#toast')).to_contain_text('Plantilla guardada')
 page.get_by_role('button',name='Guardar evento',exact=True).click();page.locator('#event-form').wait_for(state='hidden')
 assert len(current['state']['events'][0]['reminders'])==3
 page.locator('.calendar-day [data-calendar-action=edit][data-day="2026-10-30"]').first.drag_to(page.locator('[data-drop-day="2026-10-31"]'))
 assert page.locator('#event-form [name=date]').input_value()=='2026-10-31'
 page.get_by_role('button',name='Cancelar',exact=True).click();assert not current['state']['events'][0].get('excludedDates')

 page.locator('#calendar-jump').fill('2026-11');page.locator('.calendar-day [data-calendar-action=select][data-day="2026-11-06"]').click()
 page.locator('.selected-day [data-calendar-action=edit]').click();page.get_by_role('button',name='Editar solo esta ocurrencia',exact=True).click()
 page.locator('#event-form [name=date]').fill('2026-11-07');page.locator('#event-form [name=endDate]').fill('2026-11-07')
 page.locator('#event-form [name=notes]').fill('Solo esta fecha');page.get_by_role('button',name='Guardar evento',exact=True).click();page.locator('#event-form').wait_for(state='hidden')
 assert current['state']['events'][0]['excludedDates']==['2026-11-06'];assert current['state']['events'][1]['date']=='2026-11-07';assert current['state']['events'][1]['repeat']=='none'
 page.get_by_role('button',name='Plantillas',exact=True).click();page.get_by_role('button',name='Usar',exact=True).click();assert page.locator('#event-form [name=title]').input_value()=='Reunión semanal';page.get_by_role('button',name='Cancelar',exact=True).click()
 page.get_by_role('button',name='Año',exact=True).click();assert page.locator('.year-grid section').count()==12
 for width in [320,390,768,1440]:
  page.set_viewport_size({'width':width,'height':900});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
 page.get_by_role('button',name='Disponibilidad',exact=True).click();assert page.locator('[data-calendar-action=slot]').count()>0
 # Settings, project rename/archive/restore, global search, review.
 page.locator('.nav [data-view=settings]').click();page.locator('[data-action=project-rename]').click();page.locator('dialog [name=name]').fill('Proyecto renombrado');page.get_by_role('button',name='Guardar nombre',exact=True).click();page.locator('dialog').wait_for(state='hidden')
 assert current['state']['projects'][0]['name']=='Proyecto renombrado'
 page.locator('[data-action=project-archive]').click();page.locator('dialog').get_by_role('button',name='Archivar',exact=True).click();page.locator('dialog').wait_for(state='hidden');assert current['state']['projects'][0]['archived']
 page.locator('[data-action=project-archive]').click();expect(page.locator('[data-action=project-archive]')).to_have_text('Archivar');assert not current['state']['projects'][0]['archived']
 page.locator('#settings-form [name=enabled0]').uncheck();page.locator('#settings-form [name=dayStart1]').fill('10:00');page.locator('#settings-form [name=quietStart]').fill('22:00');page.locator('#settings-form [name=quietEnd]').fill('08:00');page.locator('#settings-form [name=snoozeMinutes]').fill('30');page.locator('#settings-form [name=focusGoal]').fill('90');page.get_by_role('button',name='Guardar mis reglas',exact=True).click();expect(page.locator('#toast')).to_contain_text('Reglas guardadas')
 assert current['state']['settings']['weekly'][0]['enabled']==False;assert current['state']['settings']['snoozeMinutes']==30
 page.locator('.nav [data-view=search]').click();page.locator('#global-search').fill('Trabajo');expect(page.locator('#global-results')).to_contain_text('Preparar informe')
 page.locator('.nav [data-view=history]').click();page.locator('#weekly-review-form [name=goals]').fill('Terminar el informe');page.get_by_role('button',name='Guardar revisión',exact=True).click();expect(page.locator('#toast')).to_contain_text('Revisión guardada')
 assert current['state']['settings']['weeklyReview']['goals']=='Terminar el informe'
 # Import preview is safe and repeated imports deduplicate.
 page.locator('.nav [data-view=calendar]').click();page.get_by_role('button',name='Importar calendario',exact=True).click()
 calendar='BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:test-import@example.test\r\nDTSTART:20261110T130000Z\r\nDTEND:20261110T140000Z\r\nSUMMARY:Cita importada\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n'
 page.locator('dialog input[type=file]').set_input_files({'name':'test.ics','mimeType':'text/calendar','buffer':calendar.encode()})
 expect(page.locator('dialog .notice')).to_contain_text('1 evento nuevo');page.get_by_role('button',name='Importar eventos revisados',exact=True).click();page.locator('dialog').wait_for(state='hidden')
 page.get_by_role('button',name='Importar calendario',exact=True).click();page.locator('dialog input[type=file]').set_input_files({'name':'test.ics','mimeType':'text/calendar','buffer':calendar.encode()});expect(page.locator('dialog .notice')).to_contain_text('1 evento ya existente');assert page.get_by_role('button',name='Importar eventos revisados',exact=True).is_disabled();page.get_by_role('button',name='Cancelar',exact=True).click()
 for target in ['calendar','settings','tasks','search','history']:
  page.locator('.nav [data-view='+target+']').click()
  for width in [320,390,768,1440]:
   page.set_viewport_size({'width':width,'height':900});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(target,width)
 assert not re.search(r'\b(?:JSON|ICS|RPC|SQL|JWT|UID)\b',page.locator('body').inner_text()),'Technical words visible in product UI'
 assert not errors,errors
 browser.close()
print('OK: drafts, tags, dependencies/cycles, bulk undo, saved views, single occurrence, zones, multiple alarms, templates, yearly/availability views, project lifecycle, weekly hours, quiet hours, review, global search and ICS preview/deduplication. Synthetic data only.')
