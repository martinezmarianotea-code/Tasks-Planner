"""Calendar, reminders, notes and backups with isolated synthetic responses only."""
from browser_runtime import chromium_path
from pathlib import Path
from urllib.parse import urlsplit
import copy,json,mimetypes,os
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
 page.locator('.nav [data-view=calendar]').click();assert page.locator('.calendar-day').count()==42
 page.get_by_role('button',name='Nuevo evento',exact=True).click()
 page.locator('#event-form [name=title]').fill('Reunión de seguimiento')
 page.locator('#event-form [name=date]').fill('2026-10-30');page.locator('#event-form [name=endDate]').fill('2026-10-30')
 page.locator('#event-form [name=start]').fill('10:00');page.locator('#event-form [name=end]').fill('11:00')
 page.locator('#event-form [name=repeat]').select_option('weekly');page.locator('#event-form [name=until]').fill('2026-12-31')
 page.locator('#event-form [name=location]').fill('Sala de prueba');page.locator('#event-form [name=notes]').fill('Revisar próximos pasos')
 page.get_by_role('button',name='Guardar evento',exact=True).click();page.locator('#event-form').wait_for(state='hidden')
 assert len(current['state']['events'])==1
 page.locator('.selected-day').get_by_role('button',name='Evento: Reunión de seguimiento',exact=True).wait_for()
 page.reload();page.locator('.nav [data-view=calendar]').click();assert page.locator('.selected-day .agenda-entry').count()==1
 # Series edit, conflict warning and failed save keep the form intact.
 page.locator('.selected-day .agenda-entry').click();page.locator('[name=notes]').fill('Notas actualizadas')
 fail.append(True);page.get_by_role('button',name='Guardar evento',exact=True).click()
 page.locator('#toast').filter(has_text='Conflicto de prueba').wait_for();assert page.locator('dialog').evaluate('(e)=>e.open')
 assert page.locator('[name=notes]').input_value()=='Notas actualizadas'
 page.get_by_role('button',name='Guardar evento',exact=True).click();page.locator('#event-form').wait_for(state='hidden')
 page.get_by_role('button',name='Nuevo evento',exact=True).click();page.locator('[name=title]').fill('Cita superpuesta')
 page.locator('[name=start]').fill('10:30');page.locator('[name=end]').fill('11:30');page.locator('[name=end]').dispatch_event('change')
 assert 'Reunión de seguimiento' in page.locator('#event-feedback').inner_text()
 page.get_by_role('button',name='Guardar evento',exact=True).click();page.locator('#event-form').wait_for(state='hidden')
 page.locator('[data-view=today]').click();assert page.locator('.day-main [data-calendar-action=edit]').count()==2
 page.locator('.nav [data-view=calendar]').click()
 # Skip one recurring date, archive and restore a series.
 page.locator('.selected-day').get_by_role('button',name='Evento: Reunión de seguimiento',exact=True).click()
 page.get_by_role('button',name='Omitir este día',exact=True).click();page.locator('#event-form').wait_for(state='hidden')
 assert current['state']['events'][0]['excludedDates']==['2026-10-30']
 page.get_by_role('button',name='Periodo siguiente',exact=True).click()
 page.locator('[data-calendar-action=select][data-day="2026-11-06"]').first.click()
 page.locator('.selected-day').get_by_role('button',name='Evento: Reunión de seguimiento',exact=True).click()
 page.get_by_role('button',name='Archivar serie',exact=True).click();page.locator('#event-form').wait_for(state='hidden')
 page.get_by_role('button',name='Archivados',exact=True).click();page.get_by_role('button',name='Restaurar',exact=True).click()
 page.get_by_role('button',name='Hoy',exact=True).click()
 # Multi-day, all-day event and duplicate preserve details.
 page.get_by_role('button',name='Nuevo evento',exact=True).click();page.locator('[name=title]').fill('Viaje de prueba')
 page.locator('[name=endDate]').fill('2026-11-01');page.locator('[name=allDay]').check();page.locator('[name=busy]').uncheck()
 page.get_by_role('button',name='Guardar evento',exact=True).click();page.locator('#event-form').wait_for(state='hidden')
 assert current['state']['events'][-1]['allDay']
 # Native browser downloads contain RFC data and alarms.
 with page.expect_download() as download:page.get_by_role('button',name='Descargar calendario',exact=True).click()
 text=Path(download.value.path()).read_text();assert 'BEGIN:VCALENDAR' in text and 'BEGIN:VALARM' in text and 'RRULE:FREQ=WEEKLY' in text
 # Calendar layouts and themes at narrow widths, including every mode.
 for theme in ['light','dark']:
  page.evaluate(f"PlannerAppearance.set({{theme:'{theme}'}})")
  for width in [320,390,768,1440]:
   page.set_viewport_size({'width':width,'height':850})
   for mode in ['month','week','agenda']:
    page.locator(f'[data-calendar-action=mode][data-mode={mode}]').click()
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),(theme,width,mode)
   page.locator('[data-calendar-action=mode][data-mode=month]').click()
   if width in [390,1440]:page.screenshot(path=str(OUT/f'{width}-{theme}.png'),full_page=True)
 page.set_viewport_size({'width':1440,'height':1000})
 # Explicit task reminder is delivered once, snoozed and dismissed.
 page.locator('[data-view=tasks]').click();page.get_by_role('button',name='Nueva tarea',exact=True).click()
 page.locator('[name=title]').fill('Enviar informe de prueba');page.locator('[name=due]').fill('2026-10-29')
 page.locator('[name=reminderAt]').fill('2026-10-30T08:59');page.locator('[name=notes]').fill('Detalle de la entrega')
 page.get_by_role('button',name='Guardar tarea',exact=True).click();page.locator('#task-form').wait_for(state='hidden')
 page.wait_for_function("window.__notices.filter(n=>n.body==='Enviar informe de prueba').length===1")
 page.locator('[data-view=reminders]').click();page.locator('.reminder-row').filter(has_text='Enviar informe').get_by_role('button',name='10 min',exact=True).click()
 expect(page.locator('.reminder-row').filter(has_text='Enviar informe')).not_to_contain_text('Pendiente')
 assert len(current['state']['reminderStatus'])==1
 page.locator('.reminder-row').filter(has_text='Enviar informe').get_by_role('button',name='Listo',exact=True).click()
 page.locator('.reminder-row').filter(has_text='Enviar informe').wait_for(state='hidden')
 page.locator('[data-view=tasks]').click();page.locator('#task-filter').select_option('overdue');expect(page.locator('#task-results article')).to_have_count(1)
 page.locator('.task-menu summary').click();page.get_by_role('button',name='Duplicar',exact=True).click();expect(page.locator('#task-results article')).to_have_count(2)
 page.locator('article').first.locator('summary').click();page.locator('article').first.get_by_role('button',name='Archivar',exact=True).click()
 page.locator('#task-filter').select_option('archived');expect(page.locator('#task-results article')).to_have_count(1)
 page.get_by_role('button',name='Restaurar',exact=True).click();expect(page.locator('#task-results article')).to_have_count(0)
 # Notes escape markup, persist and can be archived and restored.
 page.locator('[data-view=library]').click();page.get_by_role('button',name='Nueva nota',exact=True).click()
 page.locator('[name=title]').fill('Ideas <script>');page.locator('[name=body]').fill('<img src=x onerror=alert(1)>\nLista de prueba')
 page.locator('[name=pinned]').check();page.get_by_role('button',name='Guardar nota',exact=True).click();page.locator('#note-form').wait_for(state='hidden')
 assert page.locator('.note-card img').count()==0;assert '<img' in page.locator('.note-card').inner_text()
 page.locator('.note-card').click();page.get_by_role('button',name='Archivar',exact=True).click()
 expect(page.locator('.note-card')).to_have_count(0)
 page.get_by_role('button',name='Archivadas',exact=True).click();page.locator('.note-card').click();page.get_by_role('button',name='Restaurar',exact=True).click()
 # Restore has a preview and rejects malformed input before any write.
 page.locator('[data-view=settings]').click()
 with page.expect_download() as backup:page.get_by_role('button',name='Descargar copia de seguridad',exact=True).click()
 backup_data=Path(backup.value.path()).read_bytes();assert json.loads(backup_data)['version']==2
 page.get_by_role('button',name='Restaurar copia de seguridad',exact=True).click()
 page.locator('input[type=file]').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'broken'})
 assert page.get_by_role('button',name='Restaurar esta copia',exact=True).is_disabled()
 page.locator('input[type=file]').set_input_files({'name':'backup.json','mimeType':'application/json','buffer':backup_data})
 page.get_by_role('button',name='Restaurar esta copia',exact=True).wait_for(state='visible')
 page.wait_for_function('!document.querySelector("dialog button[type=submit]").disabled')
 assert '3 eventos' in page.locator('dialog .notice').inner_text()
 page.get_by_role('button',name='Restaurar esta copia',exact=True).click();page.locator('dialog').wait_for(state='hidden')
 assert len(current['state']['events'])==3 and len(current['state']['notes'])==1
 assert not errors,errors
 browser.close()
print('OK: events, recurrence exceptions, conflicts, archive/restore, all-day, ICS, 3 views in 2 themes/4 widths, reminders, tasks, notes, backups and XSS escaping; no real accounts or server data.')
print('Screenshots:',OUT)
