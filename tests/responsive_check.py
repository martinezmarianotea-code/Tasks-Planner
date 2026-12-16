"""Comprueba presentación sin cuentas ni escrituras en Supabase."""
from browser_runtime import chromium_path
from urllib.parse import urlsplit
import copy,json,os
from pathlib import Path
from datetime import date,timedelta
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
BASE=os.environ.get('PLANNER_TEST_URL','https://tasks-planner-two.vercel.app')
LOCAL=os.environ.get('PLANNER_LOCAL_ASSETS')=='1'
OUT=Path('/tmp/tasks-planner-responsive');OUT.mkdir(exist_ok=True)
initial=json.loads((ROOT/'web/initial.js').read_text().removeprefix('export default ').strip().rstrip(';'))
initial['tasks'] += [{'id':'layout-test','title':'Preparar los materiales y revisar la presentación de avances del proyecto de residencia profesional '+('detalle'*18),'project':'personal','duration':80,'priority':3,'context':'Laptop','due':str(date.today()+timedelta(days=3)),'subtasks':[{'title':'Revisar documentación y observaciones del equipo','done':False}]}]
widths=[320,360,390,640,768,820,1024,1280,1440,1920]
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path=chromium_path(p))
 failures=[]
 for width in widths:
  context=browser.new_context(viewport={'width':width,'height':900},service_workers='block')
  if LOCAL:
   def assets(route):
    path=urlsplit(route.request.url).path.lstrip('/') or 'index.html'
    file=ROOT/'web'/path
    if file.is_file():
     import mimetypes
     route.fulfill(body=file.read_bytes(),content_type=mimetypes.guess_type(str(file))[0] or 'application/octet-stream')
    else:route.continue_()
   context.route(BASE+'/**',assets)
  context.route('**/config.js',lambda r:r.fulfill(body="export default {mode:'local'};",content_type='application/javascript'))
  current={'revision':1,'state':copy.deepcopy(initial)}
  def api(route):
   if route.request.method=='POST':
    current.update(route.request.post_data_json);current['revision']+=1;route.fulfill(json={'revision':current['revision']})
   else:route.fulfill(json=current)
  context.route('**/api/state',api)
  page=context.new_page();page.add_init_script("if(!sessionStorage.getItem('no-fixture'))localStorage.setItem('planner-key','layout-fixture');")
  page.goto(BASE);page.get_by_role('heading',name='Tu día, con intención.').wait_for()
  if width<=640:
   positions=page.locator('.nav > button').evaluate_all('(buttons)=>buttons.map(b=>Math.round(b.getBoundingClientRect().top))');assert len(set(positions))==1,'Mobile navigation wrapped into multiple rows'
  page.locator('#day').fill(str(date.today()+timedelta(days=1)));page.locator('#day').dispatch_event('change')
  for view in ['today','calendar','tasks','history','library','settings','reminders']:
   page.locator(f'[data-view={view}]').first.click()
   page.evaluate('document.fonts.ready')
   overflowing=page.evaluate('''() => {const w=innerWidth;return [...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width&&s.position!=='fixed'&&(r.right>w+1||r.left< -1)}).map(e=>e.tagName+'.'+e.className).slice(0,8)}''')
   if page.evaluate('document.documentElement.scrollWidth > innerWidth') or overflowing:failures.append((width,view,overflowing))
   if width in [390,768,1024,1440] and view in ['today','tasks','settings']:page.screenshot(path=str(OUT/f'{width}-{view}.png'),full_page=True)
  page.locator('[data-action=new]').click();dialog=page.locator('dialog');bounds=dialog.bounding_box()
  if bounds['x']<0 or bounds['x']+bounds['width']>width+1:failures.append((width,'dialog','outside viewport'))
  if page.evaluate('document.querySelector("dialog").scrollWidth > document.querySelector("dialog").clientWidth+1'):failures.append((width,'dialog','internal overflow'))
  page.get_by_role('button',name='Cancelar',exact=True).click()
  # Login must work at the same widths, without credentials or API calls.
  page.evaluate("localStorage.clear();sessionStorage.setItem('no-fixture','1')");page.reload();page.locator('#login').wait_for()
  if page.evaluate('document.documentElement.scrollWidth > innerWidth'):failures.append((width,'login','overflow'))
  context.close()
 browser.close()
 print('Capturas:',OUT)
 print('Problemas:',failures)
 assert not failures,'Se encontraron problemas de adaptación'
 print(f'OK: {len(widths)} anchos, 7 vistas, formulario y acceso; sin desbordamientos.')
