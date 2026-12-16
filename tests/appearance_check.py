"""Appearance, contrast and task search using synthetic state; never calls Supabase."""
from browser_runtime import chromium_path
from urllib.parse import urlsplit
from pathlib import Path
import copy, json, mimetypes, os
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://tasks-planner-two.vercel.app'
OUT = Path('/tmp/tasks-planner-design'); OUT.mkdir(exist_ok=True)
state = {
 'projects': [{'id':'p','name':'Proyecto de prueba','color':'#5145cd','active':True}],
 'tasks': [
  {'id':'a','title':'Preparar propuesta','project':'p','duration':40,'priority':3,'subtasks':[],'done':False},
  {'id':'b','title':'Revisar documentación','project':'p','duration':20,'priority':2,'subtasks':[],'done':True}],
 'logs':[], 'settings':{'start':'08:00','end':'22:00','focus':40,'rest':10,'sleepDelay':10,'sleepHours':8,'notice':10,'repeat':5},
 'timer':None,'away':None,'sleep':None,
}
with sync_playwright() as p:
 browser = p.chromium.launch(headless=True, executable_path=chromium_path(p))
 context = browser.new_context(viewport={'width':1440,'height':1000},service_workers='block',color_scheme='light')
 def assets(route):
  name=urlsplit(route.request.url).path.lstrip('/') or 'index.html'
  file=ROOT/'web'/name
  if file.is_file():route.fulfill(body=file.read_bytes(),content_type=mimetypes.guess_type(str(file))[0] or 'application/octet-stream')
  else:route.abort()
 context.route(BASE+'/**',assets)
 context.route('**/config.js',lambda r:r.fulfill(body="export default {mode:'local'};",content_type='application/javascript'))
 current={'state':copy.deepcopy(state),'revision':1};writes=[];fail_next=[]
 def api(route):
  if route.request.method=='POST':
   if fail_next:
    fail_next.pop();route.fulfill(status=409,json={'error':'Conflicto de prueba'});return
   writes.append(route.request.post_data_json);current.update(writes[-1]);current['revision']+=1
   route.fulfill(json={'revision':current['revision']})
  else:route.fulfill(json=current)
 context.route('**/api/state',api)
 context.add_init_script("localStorage.setItem('planner-key','synthetic-fixture')")
 page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(BASE);page.get_by_role('heading',name='Tu día, con intención.').wait_for()
 page.screenshot(path=str(OUT/'desktop-light.png'),full_page=True)
 page.locator('[data-view=settings]').click()
 for theme in ['light','dark']:
  page.locator(f'[data-preference=theme][data-value={theme}]').click()
  for accent in ['indigo','blue','teal','rose','amber','graphite']:
   page.locator(f'[data-preference=accent][data-value={accent}]').click()
   assert page.locator('html').get_attribute('data-accent')==accent
   ratios=page.evaluate('''() => {
    const s=getComputedStyle(document.documentElement);
    const lum=c=>{const v=c.trim().replace('#','').match(/../g).map(x=>parseInt(x,16)/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);return v[0]*.2126+v[1]*.7152+v[2]*.0722};
    const ratio=(a,b)=>{a=lum(s.getPropertyValue(a));b=lum(s.getPropertyValue(b));return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
    return [ratio('--muted','--bg'),ratio('--muted','--surface'),ratio('--muted','--surface-soft'),ratio('--text','--surface'),ratio('--on-accent','--accent'),ratio('--accent','--accent-soft'),ratio('--muted','--accent-soft')];
   }''')
   assert min(ratios)>=4.5,(theme,accent,ratios)
  for font in ['sans','humanist','mono']:
   page.locator(f'[data-preference=font][data-value={font}]').click()
   for width in [320,390,768,1440]:
    page.set_viewport_size({'width':width,'height':900})
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),(theme,font,width)
 page.set_viewport_size({'width':1440,'height':1000})
 page.locator('[data-preference=accent][data-value=indigo]').click()
 page.locator('[data-preference=font][data-value=sans]').click()
 page.screenshot(path=str(OUT/'settings-dark.png'),full_page=True)
 page.reload();page.locator('[data-view=settings]').click()
 assert page.locator('html').get_attribute('data-theme')=='dark'
 assert page.locator('[data-preference=theme][data-value=dark]').get_attribute('aria-pressed')=='true'
 page.locator('[data-preference=theme][data-value=system]').click()
 page.emulate_media(color_scheme='dark');page.wait_for_function("document.documentElement.dataset.theme==='dark'")
 page.emulate_media(color_scheme='light');page.wait_for_function("document.documentElement.dataset.theme==='light'")
 page.locator('[data-view=tasks]').click();page.locator('#task-search').fill('propuesta')
 assert page.locator('#task-results article').count()==1
 assert page.locator('#task-search').evaluate('(e)=>e===document.activeElement')
 page.locator('#task-filter').select_option('done');assert page.locator('#task-results article').count()==0
 page.locator('#task-search').fill('');assert page.locator('#task-results article').count()==1
 assert 'Revisar documentación' in page.locator('#task-results').inner_text()
 page.locator('#task-filter').select_option('all')
 page.get_by_role('button',name='Nueva tarea',exact=True).click()
 page.locator('[name=title]').fill('Nueva tarea de prueba');page.get_by_role('button',name='Guardar tarea',exact=True).click()
 page.get_by_role('heading',name='Nueva tarea de prueba',exact=True).wait_for();assert len(writes)==1
 page.get_by_role('button',name='Nueva tarea',exact=True).click()
 page.locator('[name=title]').fill('Conservar este borrador');fail_next.append(True)
 page.get_by_role('button',name='Guardar tarea',exact=True).click()
 page.locator('#toast').filter(has_text='Conflicto de prueba').wait_for()
 assert page.locator('dialog').evaluate('(e)=>e.open')
 assert page.locator('[name=title]').input_value()=='Conservar este borrador'
 assert page.get_by_role('button',name='Guardar tarea',exact=True).is_enabled()
 page.get_by_role('button',name='Cancelar',exact=True).click()
 page.locator('[data-view=settings]').click()
 page.locator('[data-project-color]').evaluate("e=>e.value='#146e62'")
 page.locator('[data-project-color]').dispatch_event('change')
 page.wait_for_function("document.querySelector('[data-project-color]').value==='#146e62'")
 assert current['state']['projects'][0]['color']=='#146e62'
 fail_next.append(True);page.locator('[name=focus]').fill('45')
 page.get_by_role('button',name='Guardar mis reglas',exact=True).click()
 page.locator('#toast').filter(has_text='Conflicto de prueba').wait_for()
 assert 'Reglas guardadas' not in page.locator('#toast').inner_text()
 page.locator('[data-view=today]').click()
 page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(OUT/'mobile-light.png'),full_page=True)
 page.locator('[data-view=settings]').click();page.locator('[data-preference=theme][data-value=dark]').click()
 page.screenshot(path=str(OUT/'mobile-settings-dark.png'),full_page=True)
 assert not errors,errors
 # A second tab picks up saved preferences and changes propagate to the first.
 other=context.new_page();other.goto(BASE);other.locator('[data-view=settings]').click()
 other.locator('[data-preference=accent][data-value=teal]').click()
 page.wait_for_function("document.documentElement.dataset.accent==='teal'")
 assert page.locator('[data-preference=accent][data-value=teal]').get_attribute('aria-pressed')=='true'
 # First login must still load when the submit button has keyboard focus.
 fresh=browser.new_context(service_workers='block')
 fresh.route(BASE+'/**',assets)
 fresh.route('**/config.js',lambda r:r.fulfill(body="export default {mode:'local'};",content_type='application/javascript'))
 fresh.route('**/api/state',api)
 login=fresh.new_page();login.goto(BASE)
 login.locator('[name=key]').fill('synthetic-fixture')
 login.get_by_role('button',name='Conectar dispositivo',exact=False).click()
 login.get_by_role('heading',name='Tu día, con intención.').wait_for()
 browser.close()
print('OK: themes, six palettes, main token contrast, three fonts, persistence, system theme, tabs, search/filter, project colors, successful/failed saves and login; synthetic data only.')
print('Screenshots:',OUT)
