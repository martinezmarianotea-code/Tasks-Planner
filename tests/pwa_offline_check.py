"""Real service worker + HTTP fixture: full offline reload without production services."""
import copy,json,mimetypes,threading,time
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from browser_runtime import chromium_path
ROOT=Path(__file__).resolve().parents[1]
initial=json.loads((ROOT/'web/initial.js').read_text().removeprefix('export default ').strip().rstrip(';'))
state=copy.deepcopy(initial);revision=0;origin=''
class Fixture(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,body,status=200,mime='application/json'):
  self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(json.dumps(body).encode() if mime=='application/json' else body)
 def do_GET(self):
  path=urlsplit(self.path).path
  if path=='/config.js':return self.send(f"export default {{mode:'supabase',url:'{origin}',key:'sb_publishable_fixture'}};".encode(),mime='application/javascript')
  if path=='/rest/v1/planner_states':return self.send([{'revision':revision,'body':state}])
  file=(ROOT/'web'/(path.lstrip('/') or 'index.html')).resolve()
  if not file.is_relative_to((ROOT/'web').resolve()) or not file.is_file():return self.send({},404)
  self.send(file.read_bytes(),mime=mimetypes.guess_type(str(file))[0] or 'application/octet-stream')
 def do_POST(self):
  global state,revision
  body=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))) or b'{}');path=urlsplit(self.path).path
  if path.endswith('/planner_role'):return self.send('member')
  if path.endswith('/planner_service_status'):return self.send({'maintenance':False,'message':''})
  if path.endswith('/save_planner_state'):
   if body['expected_revision']!=revision:return self.send({'code':'40001'},409)
   state=copy.deepcopy(body['new_body']);revision+=1;return self.send({'revision':revision})
  return self.send({})
server=ThreadingHTTPServer(('127.0.0.1',0),Fixture);origin='http://127.0.0.1:'+str(server.server_port)
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,executable_path=chromium_path(p));context=browser.new_context(service_workers='allow')
  session={'access_token':'fixture','refresh_token':'fixture-refresh','expires_at':int(time.time())+3600,'user':{'id':'fixture-user','email':'fixture@example.invalid'}}
  context.add_init_script("if(!sessionStorage.getItem('seeded')){localStorage.setItem(%s,JSON.stringify(%s));sessionStorage.setItem('seeded','1')}"%(json.dumps('planner-auth:'+origin),json.dumps(session)))
  page=context.new_page();errors=[];page.on('pageerror',lambda error:errors.append(str(error)));page.goto(origin);page.get_by_role('heading',name='Tu día, con intención.').wait_for()
  assert page.evaluate("async()=>await Promise.race([navigator.serviceWorker.ready.then(()=>true),new Promise(r=>setTimeout(()=>r(false),10000))])")
  context.set_offline(True);page.reload();page.get_by_role('heading',name='Tu día, con intención.').wait_for();expect(page.locator('#sync-notice')).to_contain_text('Sin conexión')
  page.get_by_role('button',name='Nueva tarea',exact=True).click();page.locator('#task-form [name=title]').fill('Guardada sin ninguna red');page.get_by_role('button',name='Guardar tarea',exact=True).click();page.locator('#task-form').wait_for(state='hidden')
  page.reload();page.get_by_role('heading',name='Tu día, con intención.').wait_for();page.locator('.nav [data-view=tasks]').click();page.get_by_role('heading',name='Guardada sin ninguna red',exact=True).wait_for()
  context.set_offline(False);page.evaluate("window.dispatchEvent(new Event('online'))");expect(page.locator('#sync-notice')).not_to_contain_text('pendientes',timeout=15000)
  assert state['tasks'][0]['title']=='Guardada sin ninguna red';assert revision==1;assert not errors,errors
  browser.close()
finally:server.shutdown();server.server_close();thread.join(timeout=5)
print('PWA offline OK: cached config/modules, real offline reload, durable edit across reload and reconnect synchronization. Local HTTP fixture only.')
