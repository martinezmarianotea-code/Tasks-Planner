"""Local operator helpers. Never print credentials or arbitrary API responses."""
import json,os,shlex
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
REF='istnwjlbodcdjdeslebp'
def read_env():
 result={}
 for line in (ROOT/'.env').read_text().splitlines():
  for part in shlex.split(line,comments=True):
   if '=' in part:
    key,value=part.split('=',1);result[key]=value
 return result

def save_env(updates):
 path=ROOT/'.env';lines=path.read_text().splitlines()
 for key,value in updates.items():
  lines=[line for line in lines if not line.startswith(key+'=')];lines.append(key+'='+shlex.quote(value))
 temp=path.with_suffix('.env.tmp');descriptor=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
 with os.fdopen(descriptor,'w') as stream:stream.write('\n'.join(lines)+'\n')
 os.replace(temp,path);path.chmod(0o600)

def request(url,token,method='GET',body=None,apikey=None,raw=None,content_type='application/json',extra_headers=None):
 payload=raw if raw is not None else json.dumps(body).encode() if body is not None else None
 headers={'Authorization':'Bearer '+token,'Content-Type':content_type,**(extra_headers or {})}
 if apikey:headers['apikey']=apikey
 try:
  with urlopen(Request(url,data=payload,headers=headers,method=method),timeout=60) as response:
   data=response.read();return json.loads(data) if data else None
 except HTTPError as error:
  raise RuntimeError('La operación administrativa devolvió HTTP '+str(error.code)+'. Respuesta retenida para proteger credenciales.') from None

def checked_project(values):
 if values.get('SUPABASE_PROJECT_REF')!=REF:raise RuntimeError('Proyecto local inesperado.')
 data=request('https://api.supabase.com/v1/projects/'+REF,values['SUPABASE_ACCESS_TOKEN'])
 if data.get('name')!='Tasks Planner' or data.get('organization_id')!='qqwlmorhwyuxkloefwxj':raise RuntimeError('Identidad del proyecto inesperada.')
 return REF

def query(values,sql):
 return request('https://api.supabase.com/v1/projects/'+REF+'/database/query',values['SUPABASE_ACCESS_TOKEN'],'POST',{'query':sql})

def literal(value):return "'"+value.replace("'","''")+"'"
