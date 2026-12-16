"""Generate reviewable OpenAPI references from the versioned SQL RPC signatures."""
import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/api';OUT.mkdir(exist_ok=True)
roles={'planner_service_status':['public'],'planner_role':['member','support','admin','owner'],'planner_create_ticket':['member','support','admin','owner'],'planner_reply_ticket':['ticket-owner','support','admin','owner'],'planner_update_ticket':['ticket-owner','support','admin','owner'],'planner_assign_role':['admin','owner'],'planner_delete_own_account':['member','support','admin'],'save_planner_state':['member','support','admin','owner']}
notes={'save_planner_state':'Guarda solo el plan del titular con revisión optimista. Clientes sin escritura directa a planner_states.','planner_delete_own_account':'Solo el titular, confirmación ELIMINAR y autenticación de contraseña reciente comprobada en servidor.','planner_assign_role':'Sin autoascenso ni degradación propia; owner protegido. Admin asigna member/support; owner también admin.','planner_service_status':'Estado público de mantenimiento, sin datos de cuentas.'}
def operation(summary,tag,request=None,allowed=None):
 value={'summary':summary,'tags':[tag],'responses':{'200':{'description':'Operación completada'},'400':{'description':'Entrada inválida'},'401':{'description':'Sesión ausente o inválida'},'403':{'description':'Permiso insuficiente'},'409':{'description':'Conflicto de revisión'},'429':{'description':'Límite de solicitudes'},'503':{'description':'Mantenimiento o servicio no disponible'}}}
 if request is not None:value['requestBody']={'required':True,'content':{'application/json':{'schema':request}}}
 if allowed:value['x-roles']=allowed
 return value
fields=lambda names:{'type':'object','properties':{name:{'type':'string'} for name in names},'additionalProperties':False}
spec={'openapi':'3.1.0','info':{'title':'Tasks Planner · API nube','version':'0.5.0','description':'Contrato documental. Supabase Auth + REST/RPC. Sin tokens ni cuentas personales. RLS y permisos del servidor prevalecen.'},'servers':[{'url':'https://istnwjlbodcdjdeslebp.supabase.co'}],'security':[{'publishableKey':[],'sessionBearer':[]}],'components':{'securitySchemes':{'publishableKey':{'type':'apiKey','in':'header','name':'apikey'},'sessionBearer':{'type':'http','scheme':'bearer','bearerFormat':'JWT'}},'schemas':{'PlannerState':{'type':'object','required':['tasks','projects','logs','settings'],'properties':{key:{'type':kind} for key,kind in [('tasks','array'),('projects','array'),('logs','array'),('settings','object'),('events','array'),('notes','array'),('reminderStatus','object'),('schemaVersion','integer')]}}}},'paths':{}}
for name,params in [('signup',['email','password','data']),('token',['email','password','refresh_token']),('recover',['email']),('logout',[])]:
 op=operation({'signup':'Crear cuenta','token':'Iniciar o renovar sesión','recover':'Solicitar enlace de recuperación','logout':'Cerrar sesiones'}[name],'Auth',fields(params))
 if name in ['signup','token','recover']:op['security']=[{'publishableKey':[]}]
 if name=='token':op['parameters']=[{'name':'grant_type','in':'query','required':True,'schema':{'type':'string','enum':['password','refresh_token']}}]
 if name=='logout':op['parameters']=[{'name':'scope','in':'query','schema':{'type':'string','enum':['local','global','others']}}]
 if name=='signup':op['requestBody']['content']['application/json']['schema']['properties']['data']={'type':'object','properties':{'display_name':{'type':'string','maxLength':80}}}
 spec['paths']['/auth/v1/'+name]={'post':op}
spec['paths']['/auth/v1/user']={'get':operation('Consultar identidad y cambio pendiente','Auth'),'put':operation('Actualizar perfil, contraseña o solicitar cambio de correo','Auth',{'type':'object','properties':{'data':{'type':'object'},'password':{'type':'string'},'current_password':{'type':'string'},'email':{'type':'string','format':'email'}}})}
spec['paths']['/auth/v1/verify']={'get':operation('Consumir enlace de correo y redirigir a la app','Auth'),'post':operation('Verificar OTP/hash de un correo','Auth',fields(['token_hash','type']))}
spec['paths']['/auth/v1/verify']['get']['security']=[]
functions={}
for migration in sorted((ROOT/'supabase/migrations').glob('*.sql')):
 for match in re.finditer(r'create(?: or replace)? function public\.(\w+)\((.*?)\) returns (\w+)',migration.read_text(),re.I|re.S):functions[match[1]]=(match[2],match[3])
for name,(signature,result) in functions.items():
 properties={};required=[]
 for part in signature.split(','):
  if not part.strip():continue
  pieces=part.strip().split();parameter,kind=pieces[:2];schema={'type':{'integer':'integer','boolean':'boolean','jsonb':'object'}.get(kind,'string')}
  if kind=='uuid':schema['format']='uuid'
  if parameter=='new_body':schema={'$ref':'#/components/schemas/PlannerState'}
  if 'default' not in pieces:required.append(parameter)
  elif 'null' in pieces:schema['type']=[schema['type'],'null']
  properties[parameter]=schema
 allowed=roles.get(name,['admin','owner']);op=operation(notes.get(name,name),'RPC',{'type':'object','properties':properties,'required':required,'additionalProperties':False},allowed)
 if name=='planner_service_status':op['security']=[{'publishableKey':[]}]
 spec['paths']['/rest/v1/rpc/'+name]={'post':op}
for table in ['planner_states','support_tickets','support_messages']:
 spec['paths']['/rest/v1/'+table]={'get':operation('Consultar '+table+' según RLS','Datos',allowed=['authenticated'])}
spec['paths']['/storage/v1/object/public/app-releases/{file}']={'get':{'summary':'Descargar APK público firmado','tags':['Distribución'],'security':[],'parameters':[{'name':'file','in':'path','required':True,'schema':{'type':'string'}}],'responses':{'200':{'description':'APK'},'404':{'description':'Artefacto no encontrado'}}}}
local={'openapi':'3.1.0','info':{'title':'Tasks Planner · API local privada','version':'0.5.0'},'servers':[{'url':'http://127.0.0.1:8765'}],'security':[{'deviceBearer':[]}],'components':{'securitySchemes':{'deviceBearer':{'type':'http','scheme':'bearer'}}},'paths':{'/api/state':{'get':operation('Leer estado y revisión SQLite','Local'),'post':operation('Guardar estado con revisión esperada','Local',{'type':'object','required':['revision','state'],'properties':{'revision':{'type':'integer'},'state':{'type':'object'}}})},'/api/materials':{'get':operation('Enumerar biblioteca local autenticada','Local')},'/api/material':{'post':operation('Leer material validando la ruta','Local',{'type':'object','required':['path'],'properties':{'path':{'type':'string'}}})}}}
for name,value in [('cloud.openapi.json',spec),('local.openapi.json',local)]: (OUT/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
print('Referencias OpenAPI generadas sin credenciales:',len(spec['paths']),'rutas nube y',len(local['paths']),'locales.')
