"""Operaciones acotadas al proyecto Tasks Planner; nunca imprime secretos."""
import argparse,json,os,secrets,shlex,sys
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
def read_env(path):
 result={}
 if path.exists():
  for line in path.read_text().splitlines():
   try:
    for piece in shlex.split(line,comments=True):
     if '=' in piece:
      k,v=piece.split('=',1);result[k]=v
   except ValueError: pass
 return result
ENV=ROOT/'.env'
values=read_env(ENV)
def save_env(new):
 values.update(new)
 lines=ENV.read_text().splitlines()
 for key,value in new.items():
  lines=[line for line in lines if not line.startswith(key+'=')]
  lines.append(key+'='+value)
 temp=ENV.with_suffix('.env.tmp')
 fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
 with os.fdopen(fd,'w') as f:f.write('\n'.join(lines)+'\n')
 os.replace(temp,ENV);ENV.chmod(0o600)
def request(base,path,token,method='GET',body=None):
 req=Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},method=method)
 try:
  with urlopen(req,timeout=55) as r:
   raw=r.read();return json.loads(raw) if raw else {}
 except HTTPError as e:
  raw=e.read().decode(errors='replace')
  # Error text may contain credentials; report status only.
  raise SystemExit(f'{method} {path.split("?")[0]} devolvió HTTP {e.code}. Respuesta retenida para no exponer credenciales.')
def sb(path,method='GET',body=None):return request('https://api.supabase.com/v1',path,values['SUPABASE_ACCESS_TOKEN'],method,body)
def vc(path,method='GET',body=None):
 credentials=values
 separator='&' if '?' in path else '?'
 return request('https://api.vercel.com',path+separator+'teamId='+credentials['VERCEL_TEAM_ID'],credentials['VERCEL_TOKEN_ADMIN'],method,body)
def project():
 ref=values.get('SUPABASE_PROJECT_REF')
 if not ref:raise SystemExit('Falta SUPABASE_PROJECT_REF; ejecuta create primero.')
 p=sb('/projects/'+ref)
 if ref!='istnwjlbodcdjdeslebp' or p.get('organization_id')!='qqwlmorhwyuxkloefwxj' or p['name']!='Tasks Planner':raise SystemExit('Proyecto inesperado; operación detenida.')
 return ref,p
parser=argparse.ArgumentParser();parser.add_argument('action',choices=['create','status','keys','migrate','vercel','deploy','deployment','auth']);args=parser.parse_args()
if args.action=='create':
 orgs=sb('/organizations');org=next((o for o in orgs if o['id']=='qqwlmorhwyuxkloefwxj'),None)
 if not org:raise SystemExit('No se encontró la organización autorizada.')
 existing=[p for p in sb('/projects') if p['name']=='Tasks Planner' and p['organization_id']==org['id']]
 if existing:p=existing[0]
 else:
  password=values.get('SUPABASE_DB_PASSWORD') or secrets.token_urlsafe(40)
  save_env({'SUPABASE_DB_PASSWORD':password})
  p=sb('/projects','POST',{'name':'Tasks Planner','organization_slug':org['slug'],'db_pass':password,'region_selection':{'type':'smartGroup','code':'americas'},'desired_instance_size':'nano','plan':'free'})
 ref=p.get('ref') or p['id'];save_env({'SUPABASE_PROJECT_REF':ref,'SUPABASE_URL':f'https://{ref}.supabase.co'})
 print(json.dumps({k:p.get(k) for k in ['id','ref','name','region','status']}))
elif args.action=='status':
 ref,p=project();print(json.dumps({k:p.get(k) for k in ['id','name','status','region']}))
elif args.action=='keys':
 ref,p=project();keys=sb('/projects/'+ref+'/api-keys?reveal=true')
 candidates=[k for k in keys if k.get('type')=='publishable']
 if not candidates:
  legacy=sb('/projects/'+ref+'/api-keys/legacy?reveal=true')
  candidates=[k for k in (legacy if isinstance(legacy,list) else legacy.get('keys',[])) if k.get('name')=='anon']
 if not candidates:raise SystemExit('No hay clave pública; no se seleccionaron claves secretas.')
 key=candidates[0].get('api_key') or candidates[0].get('key')
 if not key:raise SystemExit('La API no devolvió el valor de la clave pública.')
 save_env({'SUPABASE_PUBLISHABLE_KEY':key});print('URL y clave pública guardadas en .env; ningún secreto mostrado.')
elif args.action=='migrate':
 ref,p=project();history=sb('/projects/'+ref+'/database/migrations')
 names={m['name'] for m in history}
 for file in sorted((ROOT/'supabase/migrations').glob('*.sql')):
  version,name=file.stem.split('_',1)
  if name in names:
   print('Ya aplicada:',name);continue
  sb('/projects/'+ref+'/database/migrations','POST',{'name':name,'query':file.read_text()})
  applied=next(m for m in sb('/projects/'+ref+'/database/migrations') if m['name']==name)
  if applied['version']!=version:
   actual=file.with_name(applied['version']+'_'+name+'.sql')
   file.rename(actual)
   print('Historial local alineado con Supabase:',actual.name)
  print('Migración aplicada:',name)
elif args.action=='vercel':
 ref,p=project();v=vc('/v9/projects/tasks-planner')
 if v.get('link',{}).get('repo')!='Tasks-Planner':raise SystemExit('Repositorio de Vercel inesperado.')
 body=[{'key':key,'value':values[key],'type':'encrypted','target':['production','preview','development']} for key in ['SUPABASE_URL','SUPABASE_PUBLISHABLE_KEY']]
 vc('/v10/projects/'+v['id']+'/env?upsert=true','POST',body)
 save_env({'VERCEL_PROJECT_ID':v['id']})
 print('Las dos variables públicas quedaron configuradas en Vercel.')
 print('Dominios:',json.dumps([d['name'] for d in vc('/v9/projects/'+v['id']+'/domains').get('domains',[])]))
elif args.action=='deploy':
 v=vc('/v9/projects/tasks-planner');link=v['link']
 d=vc('/v13/deployments','POST',{'name':'tasks-planner','project':v['id'],'target':'production','gitSource':{'type':'github','repoId':str(link['repoId']),'ref':'main'}})
 save_env({'VERCEL_DEPLOYMENT_ID':d['id']});print(json.dumps({k:d.get(k) for k in ['id','url','readyState']}))
elif args.action=='deployment':
 d=vc('/v13/deployments/'+values['VERCEL_DEPLOYMENT_ID']);print(json.dumps({k:d.get(k) for k in ['id','url','readyState','errorCode','errorMessage','alias']}))
elif args.action=='auth':
 ref,p=project();domains=vc('/v9/projects/tasks-planner/domains').get('domains',[])
 domain=next((d['name'] for d in domains if d['name'].endswith('.vercel.app')),None)
 if not domain:raise SystemExit('No se encontró dominio de producción.')
 sb('/projects/'+ref+'/config/auth','PATCH',{'site_url':'https://'+domain,'uri_allow_list':'https://'+domain+'/**','disable_signup':False,'external_email_enabled':True,**json.loads((ROOT/'supabase/auth-policy.json').read_text())})
 print('Login por correo y contraseña y dominio de retorno configurados según auth-policy.json:',domain)
