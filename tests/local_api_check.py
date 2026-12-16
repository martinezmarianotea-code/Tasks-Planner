"""Exercise local HTTP flows in a temporary checkout, never the personal SQLite database."""
import json,shutil,socket,subprocess,sys,tempfile,time
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='planner-local-api-') as folder:
 temp=Path(folder);(temp/'web').mkdir();(temp/'scripts').mkdir();(temp/'materiales').mkdir()
 for relative in ['server.py','web/initial.js','web/index.html','scripts/local_materials.py']:
  shutil.copy2(ROOT/relative,temp/relative)
 (temp/'materiales/fixture.txt').write_text('Only synthetic material')
 (temp/'materiales/outside.txt').symlink_to(temp/'server.py')
 with socket.socket() as reservation:reservation.bind(('127.0.0.1',0));port=reservation.getsockname()[1]
 server=subprocess.Popen([sys.executable,'server.py','--port',str(port)],cwd=temp,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 origin='http://127.0.0.1:'+str(port)
 def call(path,method='GET',body=None,token=None):
  headers={'Content-Type':'application/json'}
  if token:headers['Authorization']='Bearer '+token
  payload=json.dumps(body).encode() if body is not None else None
  try:
   with urlopen(Request(origin+path,data=payload,headers=headers,method=method),timeout=4) as response:return response.status,response.read()
  except HTTPError as error:return error.code,error.read()
 try:
  for _ in range(60):
   try:
    if call('/')[0]==200:break
   except (URLError,ConnectionError):time.sleep(.1)
  else:raise AssertionError('No arrancó el servidor temporal.')
  key=(temp/'data/access-key').read_text().strip()
  assert call('/api/state')[0]==401
  status,raw=call('/api/state',token=key);assert status==200;data=json.loads(raw);assert data['revision']==0
  state=data['state'];state['notes']=[{'id':'fixture','title':'Nota de prueba','body':'Sintético'}]
  assert call('/api/state','POST',{'revision':0,'state':state},key)[0]==200
  assert json.loads(call('/api/state',token=key)[1])['state']['notes'][0]['id']=='fixture'
  assert call('/api/state','POST',{'revision':0,'state':state},key)[0]==409
  assert call('/api/state','POST',{'revision':1,'state':[]},key)[0]==400
  assert call('/api/materials')[0]==401
  assert 'fixture.txt' in json.loads(call('/api/materials',token=key)[1])
  assert call('/api/material','POST',{'path':'fixture.txt'},key)==(200,b'Only synthetic material')
  assert call('/api/material','POST',{'path':'../server.py'},key)[0]==404
  assert call('/api/material','POST',{'path':'outside.txt'},key)[0]==404
  assert call('/materiales/fixture.txt')[0]==403
  assert call('/%2e%2e/server.py')[0]==404
  assert call('/.env')[0]==404
  assert call('/api/unknown','POST',{},key)[0]==404
 finally:
  server.terminate()
  try:server.wait(timeout=5)
  except subprocess.TimeoutExpired:server.kill();server.wait()
print('Local API OK: isolated startup, authorization, persistence, revision conflict, malformed input, private materials and traversal/symlink rejection. No personal database accessed.')
