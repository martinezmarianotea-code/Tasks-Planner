"""Live operations tests: only disposable accounts, tickets and roles created here."""
from pathlib import Path
import json,secrets,sys
from urllib.request import Request,urlopen
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from admin_lib import read_env,checked_project,request,query,literal,REF
values=read_env();checked_project(values);base=values['SUPABASE_URL'];public=values['SUPABASE_PUBLISHABLE_KEY']
keys=request('https://api.supabase.com/v1/projects/'+REF+'/api-keys?reveal=true',values['SUPABASE_ACCESS_TOKEN'])
admin=next(k['api_key'] for k in keys if k.get('name')=='service_role')
def call(path,method='POST',body=None,token=None,administrative=False):
 key=admin if administrative else public;headers={'apikey':key,'Content-Type':'application/json'}
 if token or administrative:headers['Authorization']='Bearer '+(admin if administrative else token)
 req=Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)
 try:
  with urlopen(req,timeout=30) as response:
   raw=response.read();return response.status,json.loads(raw) if raw else None
 except HTTPError as error:
  raw=error.read()
  try:data=json.loads(raw)
  except:data=None
  return error.code,data

def rpc(name,body=None,who=None):return call('/rest/v1/rpc/'+name,body=body or {},token=who['token'] if who else None)
created=[];deleted=set();prefix='planner-ops-'+secrets.token_hex(8);users={}
try:
 for label in ['a','b','support','owner']:
  email=prefix+'-'+label+'@example.invalid';password='Aa1!'+secrets.token_urlsafe(30)
  code,user=call('/auth/v1/admin/users',body={'email':email,'password':password,'email_confirm':True,'user_metadata':{'role':'owner'}},administrative=True)
  assert code in (200,201),'Temporary account creation failed';created.append(user['id'])
  code,session=call('/auth/v1/token?grant_type=password',body={'email':email,'password':password});assert code==200,'Fixture login failed'
  users[label]={'id':user['id'],'token':session['access_token']}
 a,b,s,o=[users[label] for label in ['a','b','support','owner']]
 query(values,'insert into planner_private.account_roles(user_id,role) values('+literal(s['id'])+"::uuid,'support'),("+literal(o['id'])+"::uuid,'owner')")
 code,data=rpc('planner_role',who=a);assert code==200 and data=='member','User metadata must not confer permissions'
 body={'tasks':[],'projects':[],'logs':[],'settings':{},'events':[],'notes':[{'id':'fixture-note','title':'Private synthetic note','body':'Not visible to support'}]}
 code,data=rpc('save_planner_state',{'expected_revision':-1,'new_body':body},a);assert code==200 and data['revision']==0
 for outsider in [b,s,o]:
  code,rows=call('/rest/v1/planner_states?select=body&user_id=eq.'+a['id'],method='GET',token=outsider['token']);assert code==200 and rows==[],'No privileged cross-account planner access'
 code,_=call('/rest/v1/planner_states?user_id=eq.'+a['id'],method='PATCH',body={'body':body},token=a['token']);assert code==403,'Even own direct writes must be denied'
 code,_=rpc('save_planner_state',{'expected_revision':0,'new_body':{**body,'notes':[{'id':'bad<id>','title':'Invalid'}]}},a);assert code==400,'Invalid IDs must be rejected'
 code,ticket=rpc('planner_create_ticket',{'ticket_subject':'Temporary support request','ticket_category':'bug','message_body':'Synthetic message only'},a);assert code==200
 for outsider in [b]:
  code,rows=call('/rest/v1/support_tickets?select=id&id=eq.'+ticket,method='GET',token=outsider['token']);assert code==200 and rows==[]
  code,_=rpc('planner_reply_ticket',{'request_id':ticket,'message_body':'Unauthorized fixture reply'},outsider);assert code==403
 code,rows=call('/rest/v1/support_tickets?select=id&id=eq.'+ticket,method='GET',token=s['token']);assert code==200 and len(rows)==1
 code,_=rpc('planner_reply_ticket',{'request_id':ticket,'message_body':'Synthetic support answer'},s);assert code==200
 code,_=rpc('planner_update_ticket',{'request_id':ticket,'new_status':'in_progress','new_priority':'high','assign_to_me':True},s);assert code in (200,204)
 code,rows=call('/rest/v1/support_messages?select=author_role,body&ticket_id=eq.'+ticket,method='GET',token=a['token']);assert code==200 and len(rows)==2 and rows[1]['author_role']=='support'
 for name in ['planner_admin_overview','planner_admin_accounts','planner_admin_audit']:
  code,_=rpc(name,who=a);assert code==403,'Members cannot access administration'
 code,_=rpc('planner_admin_accounts',who=s);assert code==403,'Support cannot enumerate accounts'
 code,rows=rpc('planner_admin_accounts',{'search_text':prefix,'page_offset':0},o);assert code==200 and len(rows)==4,'Directory test restricted to fixture addresses'
 code,_=rpc('planner_assign_role',{'target_user':b['id'],'new_role':'support'},a);assert code==403
 code,_=rpc('planner_assign_role',{'target_user':b['id'],'new_role':'support'},o);assert code in (200,204)
 code,value=rpc('planner_role',who=b);assert code==200 and value=='support'
 code,_=rpc('planner_assign_role',{'target_user':o['id'],'new_role':'member'},o);assert code==403,'Cannot demote yourself or alter protected owner role'
 # Never enable global maintenance in a live test; only verify unauthorized mutation is denied.
 code,_=rpc('planner_set_maintenance',{'enabled':True,'public_message':'Fixture'},a);assert code==403
 code,_=rpc('planner_delete_own_account',{'confirmation':'NO'},a);assert code==400
 code,_=rpc('planner_delete_own_account',{'confirmation':'ELIMINAR'},o);assert code==403
 code,_=rpc('planner_delete_own_account',{'confirmation':'ELIMINAR'},a);assert code in (200,204),'Self deletion after a fresh password login'
 deleted.add(a['id'])
 code,rows=call('/rest/v1/planner_states?select=body&user_id=eq.'+a['id'],method='GET',token=s['token']);assert code==200 and rows==[]
 code,rows=call('/rest/v1/support_tickets?select=id&id=eq.'+ticket,method='GET',token=s['token']);assert code==200 and rows==[],'Tickets cascade on self deletion'
 code,value=rpc('planner_role',who=a);assert code==200 and value=='anonymous'
 print('Live operations OK: roles, metadata spoof protection, private plans even from operators, support isolation/replies, protected role assignment, maintenance denial and fresh-password account deletion.')
finally:
 failures=[]
 if created:
  ids=','.join(literal(value)+'::uuid' for value in created)
  try:query(values,'delete from planner_private.audit_log where actor_id in ('+ids+') or target_id in ('+ids+')')
  except Exception:failures.append('fixture audit cleanup')
 for user_id in created:
  if user_id in deleted:continue
  code,_=call('/auth/v1/admin/users/'+user_id,method='DELETE',administrative=True)
  if code not in (200,204,404):failures.append('fixture account cleanup')
 if failures:raise RuntimeError('Cleanup failed: '+', '.join(failures))
 print('Disposable accounts, tickets, roles and audit entries removed; personal plans were never read or changed.')
