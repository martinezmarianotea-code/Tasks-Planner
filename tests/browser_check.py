from browser_runtime import chromium_path
from playwright.sync_api import sync_playwright
from pathlib import Path
import json, urllib.request, os
root=Path(__file__).resolve().parents[1]
key=(root/'data/access-key').read_text().strip()
def req(method='GET',body=None):
 r=urllib.request.Request('http://127.0.0.1:8765/api/state',data=json.dumps(body).encode() if body else None,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},method=method)
 return json.load(urllib.request.urlopen(r))
original=req()
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,executable_path=chromium_path(p))
  page=browser.new_page(viewport={'width':1440,'height':1050});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto('http://127.0.0.1:8765');page.locator('input[name=key]').fill(key);page.get_by_role('button',name='Conectar dispositivo').click();page.get_by_role('heading',name='Tu día, con intención.').wait_for()
  page.get_by_role('button',name='Nueva tarea').click();page.locator('input[name=title]').fill('Prueba de integración temporal');page.locator('input[name=duration]').fill('45');page.get_by_role('button',name='Guardar tarea').click()
  page.get_by_role('button',name='Mis tareas',exact=False).click();page.get_by_role('heading',name='Prueba de integración temporal').wait_for()
  second=browser.new_page();second.goto('http://127.0.0.1:8765');second.locator('input[name=key]').fill(key);second.get_by_role('button',name='Conectar dispositivo').click();second.get_by_role('button',name='Mis tareas',exact=False).click();second.get_by_role('heading',name='Prueba de integración temporal').wait_for()
  page.get_by_role('button',name='Mi día',exact=False).click();page.screenshot(path=str(root/'web-desktop.png'),full_page=True);page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(root/'web-android.png'),full_page=True)
  assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),'Desbordamiento móvil'
  assert not errors,errors
  print('Navegador: acceso, tarea persistida, sincronización entre dos sesiones y diseño móvil OK')
  browser.close()
finally:
 current=req();req('POST',{'revision':current['revision'],'state':original['state']})
 print('Datos de prueba retirados; estado original restaurado.')
