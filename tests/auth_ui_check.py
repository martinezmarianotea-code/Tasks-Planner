"""Prueba el formulario y las señales para gestores de contraseñas sin enviar correos ni crear cuentas."""
from browser_runtime import chromium_path
from urllib.parse import urlsplit
from pathlib import Path
import json,mimetypes,os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
BASE=os.environ.get('PLANNER_TEST_URL','https://tasks-planner-two.vercel.app')
LOCAL=os.environ.get('PLANNER_LOCAL_ASSETS')=='1'
OUT=Path('/tmp/tasks-planner-responsive');OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path=chromium_path(p))
 for width in [320,390,768,1440]:
  context=browser.new_context(viewport={'width':width,'height':900},service_workers='block')
  if LOCAL:
   def assets(route):
    file=ROOT/'web'/(urlsplit(route.request.url).path.lstrip('/') or 'index.html')
    if file.is_file():route.fulfill(body=file.read_bytes(),content_type=mimetypes.guess_type(str(file))[0] or 'application/octet-stream')
    else:route.continue_()
   context.route(BASE+'/**',assets)
   context.route('**/config.js',lambda r:r.fulfill(body="export default {mode:'supabase',url:'https://test.supabase.co',key:'sb_publishable_fixture'};",content_type='application/javascript'))
  sent=[]
  def auth(route):
   sent.append(route.request.url)
   if '/recover' in route.request.url:route.fulfill(json={})
   else:route.fulfill(status=400,json={'error_description':'Invalid login credentials'})
  context.route('**/auth/v1/**',auth)
  page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(BASE);page.locator('#account-form').wait_for()
  page.get_by_role('button',name='Mostrar registro de cuenta').click()
  page.locator('[name=email]').fill('layout@example.invalid')
  page.locator('[name=password]').fill('abcdefghijklmn');page.locator('[name=confirm]').fill('abcdefghijklmn')
  page.get_by_role('button',name='Crear mi cuenta',exact=True).click();page.get_by_role('alert').filter(has_text='cinco requisitos').wait_for();assert not sent
  assert page.locator('#generate-password').count()==0
  assert page.locator('#copy-password').count()==0
  assert page.locator('[name=email]').get_attribute('autocomplete')=='username'
  assert page.locator('[name=password]').get_attribute('autocomplete')=='new-password'
  assert page.locator('[name=confirm]').get_attribute('autocomplete')=='new-password'
  assert page.locator('[name=password]').get_attribute('id')=='new-password'
  password='ClaveDePrueba!2026Segura'
  page.locator('[name=password]').fill(password);page.locator('[name=confirm]').fill(password)
  assert page.locator('#strength-label').inner_text()=='Muy fuerte'
  assert page.locator('[data-valid=true]').count()==5
  page.locator('[data-toggle=password]').click();assert page.locator('[name=password]').get_attribute('type')=='text'
  page.locator('[data-toggle=password]').click();assert page.locator('[name=password]').get_attribute('type')=='password'
  page.locator('[name=confirm]').fill('Distinta!Clave1234');page.get_by_role('button',name='Crear mi cuenta',exact=True).click();page.get_by_role('alert').filter(has_text='no coinciden').wait_for();assert not sent
  assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
  page.locator('[name=confirm]').fill(password);page.screenshot(path=str(OUT/f'{width}-signup.png'),full_page=True)
  page.get_by_role('button',name='Mostrar inicio de sesión').click();page.locator('[name=password]').fill('clave-antigua')
  assert page.locator('[name=password]').get_attribute('minlength') is None
  assert page.locator('[name=password]').get_attribute('autocomplete')=='current-password'
  page.get_by_role('button',name='Iniciar sesión',exact=True).click();page.get_by_role('alert').filter(has_text='no son correctos').wait_for()
  page.get_by_role('button',name='Olvidé mi contraseña').click();page.get_by_role('button',name='Enviar enlace',exact=True).click();page.get_by_role('status').filter(has_text='Si existe una cuenta').wait_for()
  assert not errors,errors
  context.close()
 browser.close()
print('Acceso: 4 anchos, requisitos, autocompletado nativo, confirmación, visibilidad, errores y recuperación OK; sin correos reales.')
